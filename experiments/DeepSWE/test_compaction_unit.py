"""Unit test for mswea_compaction with a fake LLM API (no network, no model).

Run: <python with mini-swe-agent==2.4.6> experiments/DeepSWE/test_compaction_unit.py experiments/DeepSWE

The fake API counts tokens as chars/3.2 of the JSON it receives and raises ContextWindowExceededError above the window,
like vLLM would. The fake environment returns large outputs so the history grows fast.
"""
import json
import os
import random
import sys

os.environ["MSWEA_COST_TRACKING"] = "ignore_errors"
os.environ["MSWEA_SILENT_STARTUP"] = "1"
sys.path.insert(0, sys.argv[1])  # dir containing mswea_compaction.py

import litellm  # noqa: E402
from minisweagent.agents.default import DefaultAgent  # noqa: E402
from minisweagent.exceptions import Submitted  # noqa: E402

import mswea_compaction  # noqa: E402

WINDOW = 20000
random.seed(0)
calls = {"agent": 0, "summary": 0, "max_prompt": 0}
views = []


def fake_tokens(messages):
    return int(len(json.dumps(messages, default=str)) / 3.2)


def fake_completion(model, messages, tools=None, **kw):
    pt = fake_tokens(messages)
    if pt > WINDOW:
        raise litellm.ContextWindowExceededError(message=f"prompt {pt} > {WINDOW}", model=model, llm_provider="openai")
    if tools is None:  # summary call
        calls["summary"] += 1
        assert kw.get("max_tokens") == WINDOW // 4, kw
        assert "History to fold" in messages[1]["content"]
        text = f"SUMMARY v{calls['summary']}: edited foo.py; tests fail on test_x."
        return litellm.ModelResponse(
            choices=[{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            usage={"prompt_tokens": pt, "completion_tokens": 50, "total_tokens": pt + 50},
        )
    calls["agent"] += 1
    calls["max_prompt"] = max(calls["max_prompt"], pt)
    views.append(messages)
    n = calls["agent"]
    if n == 7:  # a format error (no tool call)
        msg = {"role": "assistant", "content": "thinking without a tool call"}
        fr = "stop"
    else:
        cmd = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT" if n >= 60 else f"cat file_{n}.py"
        msg = {"role": "assistant", "content": f"step {n}: reading more code " + "x" * random.randint(50, 400),
               "tool_calls": [{"id": f"call_{n}", "type": "function",
                               "function": {"name": "bash", "arguments": json.dumps({"command": cmd})}}]}
        fr = "tool_calls"
    return litellm.ModelResponse(choices=[{"message": msg, "finish_reason": fr}],
                                 usage={"prompt_tokens": pt, "completion_tokens": 120, "total_tokens": pt + 120})


litellm.completion = fake_completion
mswea_compaction.litellm.completion = fake_completion
import minisweagent.models.litellm_model as lm  # noqa: E402
lm.litellm.completion = fake_completion


class FakeEnv:
    def execute(self, action, **kw):
        cmd = action["command"]
        if "COMPLETE_TASK" in cmd:
            raise Submitted({"role": "exit", "content": "", "extra": {"exit_status": "Submitted", "submission": ""}})
        return {"output": f"# {cmd}\n" + "def f():\n    return 1\n" * random.randint(20, 160), "returncode": 0, "exception_info": ""}

    def get_template_vars(self, **kw):
        return {}

    def serialize(self):
        return {}


log = os.path.join(os.environ.get("TMPDIR", "/tmp"), "compaction_unit.jsonl")
if os.path.exists(log):
    os.remove(log)
model = mswea_compaction.CompactingLitellmModel(
    model_name="openai/fake", compaction_context_window=WINDOW, compaction_keep_recent_tokens=4000,
    compaction_log_path=log)
agent = DefaultAgent(model, FakeEnv(), system_template="You are a coding agent.",
                     instance_template="TASK: fix the bug in {{task}}", step_limit=100, cost_limit=0)
res = agent.run("foo.py")

# ---- checks ----
roles = [m["role"] for m in agent.messages]
print("exit:", res.get("exit_status"), "| agent calls:", calls["agent"], "| summary calls:", calls["summary"],
      "| max prompt sent:", calls["max_prompt"], "/", WINDOW, "| trajectory messages:", len(agent.messages))
assert res.get("exit_status") == "Submitted", res
assert calls["summary"] >= 2, "expected several compactions"
assert calls["max_prompt"] <= WINDOW
# full history kept in the trajectory: every agent call produced a message (assistant or format-error user msg)
assert sum(r == "assistant" for r in roles) == calls["agent"] - 1, "assistant messages missing from trajectory"
for v in views:
    assert v[0]["content"] == "You are a coding agent." and v[1]["content"].startswith("TASK:"), "head changed"
    ids = set()
    for m in v:
        if m["role"] == "assistant":
            ids |= {tc["id"] for tc in m.get("tool_calls") or []}
        if m["role"] == "tool":
            assert m["tool_call_id"] in ids, f"orphan tool result {m['tool_call_id']}"
    assert len(v) < 3 or v[2]["role"] != "tool"
compacted = [v for v in views if len(v) > 2 and "<context_summary>" in str(v[2].get("content"))]
print("views with summary:", len(compacted), "of", len(views))
events = [json.loads(line) for line in open(log)]
for e in events:
    print(f"  event {e['n']}: est {e['estimated_prompt_tokens_before']} -> {e['estimated_prompt_tokens_after']}, "
          f"steps 1-{e['summarized_steps']} summarized, fallback={e['fallback']}")
ann = [m["extra"]["compaction"] for m in agent.messages if m["role"] == "assistant"]
assert all("view_messages" in a for a in ann)
assert sum("compaction_event" in m.get("extra", {}) for m in agent.messages) == len(events)
fe = [m for m in agent.messages if m.get("extra", {}).get("interrupt_type") == "FormatError"]
assert fe and "compaction" in fe[0]["extra"], "format-error message not annotated"
ser = agent.serialize()
assert ser["info"]["compaction"]["n_compactions"] == len(events)
print("ALL CHECKS PASSED")
