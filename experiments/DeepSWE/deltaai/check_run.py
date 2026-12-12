#!/usr/bin/env python3
"""Check a Pier job dir of a DeepSWE agent run, and move aside trials that must be redone.

    check_run.py <job_dir> <subset.txt> [--quarantine DIR] [--dry-run]

Exit 0 if every task in the subset has a usable graded trial, 1 if some are missing, 2 on usage errors.

`pier run` with the same job name keeps every trial that has a result.json, including cancelled ones (only
`pier jobs resume` drops those). So without this step, a run stopped by the orchestrator, or a task that died
because the tunnel or the server went away, would stay in the results as a failure of the model.

A trial is moved to DIR/<job_name>/ (never deleted), so the next `pier run` redoes its task, when:
  - cancelled:  exception CancelledError (the run was stopped while the trial was in flight);
  - ungraded:   no verifier reward;
  - llm_error:  mini-swe-agent stopped on an LLM API or connection error (APIConnectionError, Timeout,
                InternalServerError, ...): the server or the tunnel failed, not the model;
  - no_steps:   the agent never took a step (setup failure).
Everything else is kept as a real result, including reward 0, LimitsExceeded, RepeatedFormatError,
AgentTimeoutError, and BadRequestError/ContextWindowExceededError (reported, since rerunning would not help).
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

LLM_ERRORS = {
    "APIConnectionError", "APIError", "APITimeoutError", "Timeout", "InternalServerError", "ServiceUnavailableError",
    "BadGatewayError", "RateLimitError", "AuthenticationError", "PermissionDeniedError", "NotFoundError",
    "OpenAIError", "ConnectError", "ConnectTimeout", "ReadTimeout", "ReadError", "RemoteProtocolError",
    "ConnectionError", "ConnectionRefusedError", "ConnectionResetError",
}
HARNESS_WARN = {"BadRequestError", "ContextWindowExceededError", "UnprocessableEntityError"}


def classify(trial: Path) -> tuple[str, str, dict]:
    """Return (verdict, reason, info). verdict is keep or redo."""
    r = json.loads((trial / "result.json").read_text())
    exc = (r.get("exception_info") or {}).get("exception_type")
    rewards = (r.get("verifier_result") or {}).get("rewards") or {}
    traj = trial / "agent" / "mini-swe-agent.trajectory.json"
    exit_status, steps = None, r.get("n_agent_steps")
    if traj.exists():
        try:
            d = json.loads(traj.read_text())
            exit_status = (d.get("info") or {}).get("exit_status")
            steps = sum(1 for m in d.get("messages", []) if m.get("role") == "assistant")
        except (OSError, ValueError):
            pass
    info = {"task": (r.get("task_name") or "").split("/")[-1], "reward": rewards.get("reward"),
            "exit_status": exit_status, "exception": exc, "steps": steps}
    if exc == "CancelledError":
        return "redo", "cancelled", info
    if exit_status in LLM_ERRORS:
        return "redo", f"llm_error:{exit_status}", info
    if rewards.get("reward") is None:
        return "redo", f"ungraded:{exc}", info
    if not steps:
        return "redo", f"no_steps:{exc}", info
    return "keep", f"harness_warning:{exit_status}" if exit_status in HARNESS_WARN else "", info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("job_dir", type=Path)
    ap.add_argument("subset", type=Path)
    ap.add_argument("--quarantine", type=Path, default=None)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    tasks = [t.strip() for t in a.subset.read_text().splitlines() if t.strip()]
    qdir = (a.quarantine or a.job_dir.parent / "_quarantine") / a.job_dir.name

    good: dict[str, dict] = {}
    redo: list[str] = []
    warn: list[str] = []
    if a.job_dir.is_dir():
        for trial in sorted(p for p in a.job_dir.iterdir() if (p / "result.json").exists()):
            try:
                verdict, reason, info = classify(trial)
            except (OSError, ValueError) as e:
                verdict, reason, info = "redo", f"unreadable:{type(e).__name__}", {"task": trial.name}
            if verdict == "keep" and info["task"] not in good:
                good[info["task"]] = info
                if reason:
                    warn.append(f"{info['task']} ({reason})")
                continue
            if verdict == "keep":
                reason = "duplicate"
            redo.append(f"{info['task'] or trial.name} ({reason})")
            if not a.dry_run:
                qdir.mkdir(parents=True, exist_ok=True)
                dest = qdir / trial.name
                if dest.exists():
                    dest = qdir / f"{trial.name}.{int(time.time())}"
                shutil.move(str(trial), str(dest))

    n_good = sum(1 for t in tasks if t in good)
    resolved = sum(1 for t in tasks if t in good and good[t]["reward"] == 1)
    missing = [t for t in tasks if t not in good]
    moved = "would move" if a.dry_run else f"moved to {qdir}"
    print(f"check {a.job_dir.name}: {n_good}/{len(tasks)} tasks graded, {resolved} resolved; "
          f"{len(missing)} to (re)do" + (f"; {len(redo)} trials {moved}: {', '.join(redo)}" if redo else ""))
    if warn:
        print(f"check {a.job_dir.name}: kept but worth a look (harness errors): {', '.join(warn)}")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
