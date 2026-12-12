"""Run the agent on one SWE-Bench-Pro instance and extract its patch.

Mirrors `SWE_bench_verified/instance.py::run_instance` with three Pro changes:
  1. repo path is /app;
  2. `regression_test_cmd` is the repo's generic unit-test command (no gold info);
  3. patch extraction INCLUDES new source files created by the agent (see
     patch_filter.py) instead of `git add -u`, which drops them;
  4. a wall-clock agent budget (V2 locked protocol: 50 min, env PRO_TASK_BUDGET_SEC,
     default 3000). When it expires, the patch as it stands is captured and saved as
     <id>.diff, and the sandbox is shut down. The partial patch is still graded.
"""
import os
import threading
import shlex
import sys
import traceback
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from SWE_bench_verified.config import AgentArgs, InstanceResult  # noqa: E402
from SWE_bench_verified.instance import prepare_yaml_for_instance  # noqa: E402
from SWE_bench_verified.shell_utils import Logger, execute_command_via_shell_run  # noqa: E402

from SWE_bench_pro import pro_data  # noqa: E402
from SWE_bench_pro.docker_client import REPO_PATH  # noqa: E402
from SWE_bench_pro.patch_filter import keep_new_file  # noqa: E402


def _sh(mcp_client, cmd, logger):
    return execute_command_via_shell_run(
        mcp_client, cmd, logger=logger, allow_failure=True, log_output=False
    )


def extract_patch(mcp_client, logger) -> str:
    """Tracked modifications + agent-created source files, excluding tests/scratch."""
    _sh(mcp_client, f"cd {REPO_PATH} && git reset -q HEAD . 2>/dev/null; git add -u", logger)
    listing = _sh(
        mcp_client,
        f"cd {REPO_PATH} && touch /tmp/.preexisting_untracked && "
        "{ git ls-files --others --exclude-standard | grep -vxF -f /tmp/.preexisting_untracked || true; }",
        logger,
    ).get("output", "")
    new_files = [f.strip() for f in listing.splitlines() if f.strip()]
    kept = [f for f in new_files if keep_new_file(f)]
    dropped = sorted(set(new_files) - set(kept))
    if dropped:
        logger(f"[patch] excluded new files (tests/scratch): {dropped}")
    if kept:
        logger(f"[patch] including new source files: {kept}")
        _sh(mcp_client, f"cd {REPO_PATH} && git add -- " + " ".join(shlex.quote(f) for f in kept), logger)
    # Write the diff to a file and read it with fs_read: shell_run output is
    # truncated to 10k chars by DockerExecClient, which corrupts larger patches.
    _sh(mcp_client, f"cd {REPO_PATH} && git diff --cached > /tmp/.model_patch.diff", logger)
    res = mcp_client.invoke("fs_read", {"path": "/tmp/.model_patch.diff"})
    if isinstance(res, dict) and "data" in res:
        return res["data"]
    logger(f"[patch] fs_read of patch failed: {res}")
    return ""


# ---- budget enforcement at the LLM layer ----------------------------------------------
# Shutting the sandbox down is not enough: the agent loop would keep calling the LLM
# (paying for it) until the outer watchdog. Every LLM call goes through
# harness.llms.client.LLMClient.completion, so once a task's budget expires, any further
# call from that task's worker thread raises immediately and the workflow unwinds.
_CANCELLED_THREADS: set = set()


class BudgetExpired(RuntimeError):
    pass


def _install_llm_budget_guard():
    from harness.llms import client as llm_client_mod
    cls = llm_client_mod.LLMClient
    if getattr(cls.completion, "_budget_guarded", False):
        return
    orig = cls.completion

    def completion(self, *a, **k):
        if threading.get_ident() in _CANCELLED_THREADS:
            raise BudgetExpired("agent budget expired (V2 locked protocol)")
        return orig(self, *a, **k)

    completion._budget_guarded = True
    cls.completion = completion


def run_pro_instance(instance, agent, mcp_client, args, output_dir: Path, save_logs=False) -> InstanceResult:
    instance_id = instance["instance_id"]
    logger = Logger(
        mcp_client=mcp_client,
        log_file=str(output_dir / f"{instance_id}_full.log"),
        host_log_path=output_dir / f"{instance_id}_full.log" if save_logs else None,
        event_log_path=str(output_dir / f"{instance_id}_agent_events.log"),
        host_event_log_path=output_dir / f"{instance_id}_agent_events.log",
        deduplicate=True,
    )
    logger(f"\n{'#'*80}\nProcessing instance: {instance_id}\n{'#'*80}\n")

    budget = int(os.environ.get("PRO_TASK_BUDGET_SEC", "3000"))
    _install_llm_budget_guard()
    worker = threading.get_ident()
    budget_state = {"fired": False, "patch": None}
    lock = threading.Lock()

    def _budget_expired():
        with lock:
            budget_state["fired"] = True
            _CANCELLED_THREADS.add(worker)
            logger(f"[budget] {budget}s agent budget expired; capturing patch and stopping sandbox")
            try:
                p = extract_patch(mcp_client, logger)
            except Exception as e:  # noqa: BLE001
                logger(f"[budget] patch capture failed: {e}")
                p = ""
            if p.strip():
                p = p if p.endswith("\n") else p + "\n"
                (output_dir / f"{instance_id}.diff").write_text(p)
            (output_dir / f"{instance_id}.budget_expired").write_text(str(budget))
            budget_state["patch"] = p
            try:
                mcp_client.close()
            except Exception:  # noqa: BLE001
                pass

    timer = threading.Timer(budget, _budget_expired) if budget > 0 else None
    if timer:
        timer.daemon = True
        timer.start()
    try:
        custom_yaml = prepare_yaml_for_instance(
            args.workflow_file, instance, REPO_PATH, output_dir, conda_env_name="base"
        )
        with open(custom_yaml) as f:
            y = yaml.safe_load(f)
        y["parameters"]["regression_test_cmd"] = pro_data.REGRESSION_TEST_CMD.get(instance["repo"], "")
        with open(custom_yaml, "w") as f:
            yaml.dump(y, f, default_flow_style=False)

        agent.run(
            AgentArgs(workflow_file=custom_yaml, model=args.model,
                      problem_statement=instance["problem_statement"]),
            external_logger=logger,
        )

        with lock:
            if timer:
                timer.cancel()
            _CANCELLED_THREADS.discard(worker)
            patch_text = budget_state["patch"] if budget_state["fired"] else extract_patch(mcp_client, logger)
        if patch_text and patch_text.strip():
            if not patch_text.endswith("\n"):
                patch_text += "\n"
            (output_dir / f"{instance_id}.diff").write_text(patch_text)
            return InstanceResult(instance_id=instance_id, success=True, patch=patch_text)
        return InstanceResult(instance_id=instance_id, success=False, error="No patch found")
    except Exception as e:
        if timer:
            timer.cancel()
        _CANCELLED_THREADS.discard(worker)
        if budget_state["fired"] and (budget_state["patch"] or "").strip():
            logger(f"[budget] agent stopped by budget; returning captured partial patch")
            return InstanceResult(instance_id=instance_id, success=True, patch=budget_state["patch"])
        logger(f"Error processing {instance_id}: {e}\n{traceback.format_exc()}")
        return InstanceResult(instance_id=instance_id, success=False, error=str(e))
