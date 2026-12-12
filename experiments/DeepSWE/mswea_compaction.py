"""Context compaction for mini-swe-agent. This module runs INSIDE the task container.

`CompactingLitellmModel` is mini-swe-agent's `LitellmModel` with one addition. Before each
model call it estimates the prompt size. If the prompt would come close to the model's
context window, the oldest steps are replaced by a summary that the same model writes.
- The agent's own message list (what gets saved as the trajectory) is never modified.
  Only the list sent to the API changes.
- Without this, the API rejects an over-long prompt with ContextWindowExceededError and
  mini-swe-agent ends the task.

What the model sees after a compaction:
    [system, task (the first user message, verbatim), summary of steps 1..k, steps k+1..n verbatim]
- Later compactions fold the previous summary plus the next block of steps into a new summary.
- Cuts only fall right before an assistant or user message, so a tool result always stays with
  the call that produced it.

Settings come from the mini-swe-agent config (`-c model.<name>=<json value>`); see CompactionConfig.

Logging:
- Each compaction is appended as one JSON line to `compaction_log_path` (default
  /logs/agent/compaction.jsonl when that directory exists, i.e. in Pier).
- It is also attached to the next assistant message as `extra.compaction_event`.
- Every assistant message records the context state in `extra.compaction`.
- Summary-call cost is added to that message's `extra.cost`, so it counts toward the agent's cost limit.

pier_ext_compaction.py copies this file into the mini-swe-agent tool environment and selects this class.
"""

import json
import logging
import time
from pathlib import Path
from typing import Any

import litellm

from minisweagent.exceptions import FormatError
from minisweagent.models import GLOBAL_MODEL_STATS
from minisweagent.models.litellm_model import LitellmModel, LitellmModelConfig
from minisweagent.models.utils.retry import retry

logger = logging.getLogger("compaction")

SUMMARY_SYSTEM_PROMPT = """You are compressing the working history of an autonomous coding agent so that it can keep working \
with a shorter context. The agent will see your summary in place of the history, followed by its most recent steps verbatim. \
Write a summary that lets it continue without redoing work. Cover:

1. Progress: what has been done so far, in order, briefly.
2. Code changes: every file the agent created, modified or deleted, and what it changed (functions, classes, key logic). \
Be complete here.
3. Codebase knowledge: relevant files, functions and conventions the agent found; how to build and run the tests.
4. Verification: commands, tests or scripts the agent ran and their latest results, including remaining failures and \
their error messages.
5. Dead ends: approaches the agent tried that failed, and why.
6. Next steps: what the agent was about to do.

Be factual and specific (paths, names, commands, error messages). Do not add anything that is not in the history. \
Do not restate the task statement; the agent keeps it verbatim. Write at most about 1500 words. \
Output only the summary itself: no preamble, no commentary about this request, and no commands or tool calls."""

SUMMARY_MESSAGE_TEMPLATE = """<context_summary>
Your conversation became too long for the context window, so your earlier steps (1-{n_steps}) have been replaced by the \
summary below, which was written from those steps. The task statement above is unchanged. Your most recent steps follow \
after this message, verbatim.

{summary}
</context_summary>"""


class CompactionConfig(LitellmModelConfig):
    compaction_enabled: bool = True
    compaction_context_window: int = 262144
    """Context window of the served model, in tokens (vLLM --max-model-len)."""
    compaction_trigger_fraction: float = 0.85
    """Compact when the estimated prompt exceeds this fraction of the window."""
    compaction_keep_recent_tokens: int = 40000
    """Roughly how many tokens of the most recent steps to keep verbatim."""
    compaction_summary_max_tokens: int = 16384
    """max_tokens for the summary call (includes any thinking tokens, so leave room)."""
    compaction_summary_model_kwargs: dict[str, Any] = {}
    """Extra API arguments for the summary call only, e.g. {"chat_template_kwargs": {"enable_thinking": false}}."""
    compaction_max_chars_per_output: int = 4000
    """Tool outputs longer than this are cut to their head and tail in the summarizer's input."""
    compaction_log_path: str | None = None
    """JSONL log of compaction events. Default: /logs/agent/compaction.jsonl if /logs/agent exists."""


def _api_view(msg: dict) -> dict:
    return {k: v for k, v in msg.items() if k != "extra"}


def _chars(msgs: list[dict]) -> int:
    return sum(len(json.dumps(_api_view(m), ensure_ascii=False, default=str)) for m in msgs)


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]}\n[... {len(text) - 2 * half} characters omitted ...]\n{text[-half:]}"


def _content_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return str(content)


class CompactingLitellmModel(LitellmModel):
    def __init__(self, **kwargs):
        super().__init__(config_class=CompactionConfig, **kwargs)
        self._summary = ""            # current summary of body[:self._covered]
        self._covered = 0             # number of body messages (after system+task) folded into the summary
        self._summarized_steps = 0    # assistant turns folded into the summary
        self._events: list[dict] = []
        self._pending_event: dict | None = None
        self._pending_cost = 0.0
        # Last call, for estimating the next prompt: tokens the server counted, the view it was
        # sent and the compaction state at the time.
        self._last: dict | None = None
        self._tokens_per_char = 1 / 3.0   # conservative until calibrated on a real response
        log = self.config.compaction_log_path
        if log is None and Path("/logs/agent").is_dir():
            log = "/logs/agent/compaction.jsonl"
        self._log_path = Path(log) if log else None

    # ---------- public API used by DefaultAgent ----------

    def query(self, messages: list[dict], **kwargs) -> dict:
        cfg = self.config
        if not cfg.compaction_enabled or len(messages) <= 2:
            return self._query_view(messages, messages, **kwargs)
        est = self._estimate_tokens(messages)
        if est > cfg.compaction_trigger_fraction * cfg.compaction_context_window:
            self._compact(messages, est)
        view = self._view(messages)
        return self._query_view(messages, view, est_before=est, **kwargs)

    def serialize(self) -> dict:
        data = super().serialize()
        data["info"]["compaction"] = {
            "config": {k: v for k, v in self.config.model_dump(mode="json").items() if k.startswith("compaction_")},
            "n_compactions": len(self._events),
            "events": self._events,
        }
        return data

    # ---------- internals ----------

    def _view(self, messages: list[dict]) -> list[dict]:
        head, body = messages[:2], messages[2:]
        if not self._summary:
            return list(messages)
        summary_msg = {
            "role": "user",
            "content": SUMMARY_MESSAGE_TEMPLATE.format(n_steps=self._summarized_steps, summary=self._summary),
        }
        return [*head, summary_msg, *body[self._covered:]]

    def _estimate_tokens(self, messages: list[dict]) -> int:
        """Estimated prompt tokens of the view that would be sent now (before any new compaction)."""
        view = self._view(messages)
        last = self._last
        if last and last["covered"] == self._covered and last["n_messages"] <= len(messages):
            # Same compaction state as the last call: exact tokens for what was sent then, plus the
            # reply (completion tokens, an overestimate if thinking is dropped from history), plus
            # an estimate for messages appended since.
            new = [m for m in messages[last["n_messages"]:] if m.get("role") != "assistant"]
            return int(last["prompt_tokens"] + last["completion_tokens"] + _chars(new) * self._tokens_per_char)
        return int(_chars(view) * self._tokens_per_char)

    def _query_view(self, messages: list[dict], view: list[dict], est_before: int | None = None, **kwargs) -> dict:
        try:
            message = super().query(view, **kwargs)
        except FormatError as e:
            extra = e.messages[0].setdefault("extra", {})
            self._record_usage(messages, view, extra.get("response"))
            self._annotate(extra, view, est_before)
            raise
        self._record_usage(messages, view, message["extra"].get("response"))
        self._annotate(message["extra"], view, est_before)
        return message

    def _annotate(self, extra: dict, view: list[dict], est_before: int | None) -> None:
        extra["compaction"] = {
            "view_messages": len(view),
            "covered_messages": self._covered,
            "summarized_steps": self._summarized_steps,
            "n_compactions": len(self._events),
            "estimated_prompt_tokens": est_before,
        }
        if self._pending_event is not None:
            extra["compaction_event"] = self._pending_event
            self._pending_event = None
        if self._pending_cost:
            extra["cost"] = extra.get("cost", 0.0) + self._pending_cost
            self._pending_cost = 0.0

    def _record_usage(self, messages: list[dict], view: list[dict], response: Any) -> None:
        usage = (response or {}).get("usage") if isinstance(response, dict) else None
        if not usage or not usage.get("prompt_tokens"):
            return
        self._last = {
            "covered": self._covered,
            "n_messages": len(messages),
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage.get("completion_tokens") or 0,
        }
        chars = _chars(view)
        if chars:
            # Calibrate chars->tokens on the real tokenizer, with a 10% safety margin.
            self._tokens_per_char = max(1 / 6.0, min(1 / 1.5, 1.1 * usage["prompt_tokens"] / chars))

    def _choose_cut(self, body: list[dict]) -> int:
        """Body index where the verbatim tail starts: keep about keep_recent_tokens, start at an assistant/user message."""
        budget = self.config.compaction_keep_recent_tokens
        tail_tokens = 0.0
        cut = len(body)
        best = None
        for i in range(len(body) - 1, self._covered, -1):
            tail_tokens += _chars([body[i]]) * self._tokens_per_char
            if body[i].get("role") in ("assistant", "user"):
                if tail_tokens > budget and best is not None:
                    break
                best = i
        if best is not None:
            cut = best
        return cut

    def _compact(self, messages: list[dict], est: int) -> None:
        head, body = messages[:2], messages[2:]
        cut = self._choose_cut(body)
        if cut <= self._covered:
            logger.warning("Compaction: nothing left to fold (tail is a single step); sending as is.")
            return
        steps = body[self._covered:cut]
        t0 = time.time()
        first_step = self._summarized_steps + 1
        n_new_steps = sum(1 for m in steps if m.get("role") == "assistant")
        summary, cost, usage, fallback = self._summarize(_content_text(head[1].get("content")), steps, first_step)
        self._summary = summary
        self._covered = cut
        self._summarized_steps += n_new_steps
        self._pending_cost += cost
        event = {
            "n": len(self._events) + 1,
            "timestamp": time.time(),
            "seconds": round(time.time() - t0, 1),
            "estimated_prompt_tokens_before": est,
            "messages_total": len(messages),
            "covered_messages": self._covered,
            "summarized_steps": self._summarized_steps,
            "estimated_prompt_tokens_after": int(_chars(self._view(messages)) * self._tokens_per_char),
            "summary_chars": len(summary),
            "summary_usage": usage,
            "summary_cost": cost,
            "fallback": fallback,
            "summary": summary,
        }
        self._events.append(event)
        self._pending_event = event
        logger.warning(
            f"Compaction #{event['n']}: ~{est} tokens -> ~{event['estimated_prompt_tokens_after']}; "
            f"steps 1-{self._summarized_steps} summarized in {event['seconds']}s"
        )
        if self._log_path:
            try:
                with self._log_path.open("a") as f:
                    f.write(json.dumps(event, default=str) + "\n")
            except OSError as e:
                logger.warning(f"Could not write compaction log: {e}")

    def _render_steps(self, steps: list[dict], first_step: int) -> list[str]:
        """Render steps as text blocks, one per message, for the summarizer."""
        lim = self.config.compaction_max_chars_per_output
        blocks, step = [], first_step - 1
        for m in steps:
            role = m.get("role")
            if role == "assistant":
                step += 1
                text = f"### Step {step}: assistant\n{_clip(_content_text(m.get('content')), lim)}"
                for tc in m.get("tool_calls") or []:
                    fn = (tc.get("function") or {}) if isinstance(tc, dict) else {}
                    args = fn.get("arguments", "")
                    try:
                        args = json.loads(args).get("command", args)
                    except Exception:
                        pass
                    text += f"\n[bash command]\n{_clip(str(args), lim)}"
                blocks.append(text)
            elif role == "tool":
                blocks.append(f"[command output]\n{_clip(_content_text(m.get('content')), lim)}")
            else:
                blocks.append(f"[{role} message]\n{_clip(_content_text(m.get('content')), lim)}")
        return blocks

    def _summarize(self, task: str, steps: list[dict], first_step: int) -> tuple[str, float, dict, bool]:
        """Fold `steps` into the running summary. Splits the input into chunks if it is too long for one call."""
        cfg = self.config
        # The summarizer's input (history + previous summary + task + instructions) must fit the window with room for
        # its output. Budget for the history part: 60% of the window minus the output, never below 30% of the window.
        input_tokens = max(0.6 * cfg.compaction_context_window - self._summary_max_tokens(), 0.3 * cfg.compaction_context_window)
        max_input_chars = int(input_tokens / self._tokens_per_char)
        blocks = self._render_steps(steps, first_step)
        chunks, cur, size = [], [], 0
        for b in blocks:
            if cur and size + len(b) > max_input_chars:
                chunks.append(cur)
                cur, size = [], 0
            cur.append(_clip(b, max_input_chars))
            size += len(cur[-1])
        if cur:
            chunks.append(cur)

        summary, total_cost, usage_total, fallback = self._summary, 0.0, {}, False
        for chunk in chunks:
            user = (
                f"Task statement (for reference only; it stays visible to the agent):\n<task>\n{_clip(task, 8000)}\n</task>\n\n"
                + (f"Summary of the earlier history:\n<previous_summary>\n{summary}\n</previous_summary>\n\n" if summary else "")
                + "History to fold into the summary:\n<history>\n" + "\n\n".join(chunk) + "\n</history>\n\n"
                + "Write the updated summary, covering everything in the previous summary and in this history."
            )
            msgs = [{"role": "system", "content": SUMMARY_SYSTEM_PROMPT}, {"role": "user", "content": user}]
            text, cost, usage = self._summary_call(msgs)
            total_cost += cost
            for k, v in (usage or {}).items():
                if isinstance(v, int):
                    usage_total[k] = usage_total.get(k, 0) + v
            if text.strip():
                summary = text.strip()
            else:
                fallback = True
                summary = self._mechanical_summary(summary, chunk)
        return summary, total_cost, usage_total, fallback

    def _summary_max_tokens(self) -> int:
        """Output budget of the summary call, capped at a quarter of the window."""
        return min(self.config.compaction_summary_max_tokens, self.config.compaction_context_window // 4)

    def _summary_call(self, msgs: list[dict]) -> tuple[str, float, dict]:
        cfg = self.config
        kwargs = cfg.model_kwargs | cfg.compaction_summary_model_kwargs | {"max_tokens": self._summary_max_tokens()}
        try:
            for attempt in retry(logger=logger, abort_exceptions=self.abort_exceptions):
                with attempt:
                    response = litellm.completion(model=cfg.model_name, messages=msgs, **kwargs)
        except Exception as e:
            logger.warning(f"Summary call failed ({type(e).__name__}: {e}); using a mechanical summary.")
            return "", 0.0, {}
        cost = self._calculate_cost(response)["cost"]
        GLOBAL_MODEL_STATS.add(cost)
        usage = response.usage.model_dump() if getattr(response, "usage", None) else {}
        return _content_text(response.choices[0].message.content), cost, usage

    @staticmethod
    def _mechanical_summary(previous: str, chunk: list[str]) -> str:
        """Fallback when the model returns no summary: the previous summary plus the commands that were run."""
        cmds = [b.split("[bash command]\n", 1)[1][:300] for b in chunk if "[bash command]\n" in b]
        return (previous + "\n\n" if previous else "") + "Commands run in the summarized steps (outputs omitted):\n" + "\n".join(
            f"- {c}" for c in cmds
        )
