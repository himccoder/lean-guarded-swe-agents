"""Unit test for mswea_guard (control mode) with mini-swe-agent's DeterministicModel: no network, no model.

Run: <python with mini-swe-agent==2.4.6> experiments/DeepSWE/test_guard_unit.py experiments/DeepSWE
Script: echo hi -> submit (must be refused) -> echo more -> submit (must go through, cap 1).
Also: guard_mode=off submits at once; cap 2 refuses twice; a submit with a non-zero exit is not a submission.
"""
import json
import os
import sys
import tempfile

os.environ["MSWEA_COST_TRACKING"] = "ignore_errors"
os.environ["MSWEA_SILENT_STARTUP"] = "1"
sys.path.insert(0, sys.argv[1])

from minisweagent.agents.default import DefaultAgent  # noqa: E402
from minisweagent.models.test_models import DeterministicModel, make_output  # noqa: E402

import mswea_guard  # noqa: E402

SUB = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"


def run(mode, cap, cmds):
    log = tempfile.mktemp(suffix=".jsonl")
    model = DeterministicModel(outputs=[make_output(f"step {i}", [{"command": c}]) for i, c in enumerate(cmds)])
    env = mswea_guard.GuardedLocalEnvironment(guard_mode=mode, guard_max_rejections=cap, guard_log=log)
    agent = DefaultAgent(model, env, system_template="sys", instance_template="{{task}}", cost_limit=0, step_limit=0)
    out = agent.run("task")
    events = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    traj = agent.serialize()
    return out, agent, events, traj


# 1. control, cap 1
out, agent, ev, traj = run("control", 1, ["echo hi", SUB, "echo more", SUB])
assert out["exit_status"] == "Submitted", out
assert agent.n_calls == 4, agent.n_calls
obs = [m["content"] for m in agent.messages if m["role"] == "user"][1:]
assert mswea_guard.CONTROL_MESSAGE in obs[1], obs[1]
assert "COMPLETE_TASK" not in obs[1].split("submit again")[0], "refusal must not look like a submission"
assert [e["event"] for e in ev] == ["refused", "accepted"], ev
assert ev[1]["reason"] == "rejection cap reached"
cfg = traj["info"]["config"]["environment"]
assert cfg["guard_rejections"] == 1 and len(cfg["guard_events"]) == 2, cfg
assert traj["info"]["config"]["environment_type"] == "mswea_guard.GuardedLocalEnvironment"
print("control cap1 OK:", [e["event"] for e in ev])

# 2. off: first submission ends the run
out, agent, ev, _ = run("off", 1, ["echo hi", SUB])
assert out["exit_status"] == "Submitted" and agent.n_calls == 2 and ev == []
print("off OK")

# 3. cap 2: two refusals
out, agent, ev, _ = run("control", 2, [SUB, SUB, SUB])
assert [e["event"] for e in ev] == ["refused", "refused", "accepted"] and agent.n_calls == 3, ev
print("control cap2 OK")

# 4. a failing command whose output starts with the marker is not a submission
out, agent, ev, _ = run("control", 1, ["echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT; false", SUB, SUB])
assert [e["event"] for e in ev] == ["refused", "accepted"] and agent.n_calls == 3, ev
print("nonzero-exit OK")

# 5. guard mode without an installed bundle fails open: the submission is accepted and the error is logged
#    (replaces the 12-08 check that guard mode raised NotImplementedError, from before guard mode existed)
if not (mswea_guard.DATA_DIR / "spec" / "spec.json").is_file():
    out, agent, ev, _ = run("guard", 1, [SUB])
    assert out["exit_status"] == "Submitted" and [e["event"] for e in ev] == ["accepted"], ev
    assert ev[0]["reason"] == "guard error (fail open)" and "no guard bundle" in ev[0]["guard_error"], ev
    print("guard fail-open OK")

# 6. test-ID lists: a name with U+0085 (a Unicode line break) is split the same way on both sides (gate v2.1)
s = 'a::t "\x84\x85\x86"\nb::u\n'
assert mswea_guard.lost_tests(s.splitlines(), s.splitlines())[0] == []
print("test-id splitting OK")
print("ALL GUARD UNIT TESTS PASSED")
