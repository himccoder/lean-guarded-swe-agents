"""Scan agent event logs for malformed chat histories sent to the LLM.

Flags any `tool` message whose tool_call_id was not declared by the immediately
preceding assistant message (an "orphan"), which strict APIs such as DeepSeek
reject with HTTP 400. Also counts steps that ended with an LLM BadRequestError.

Usage:
  .venv/bin/python experiments/SWE_bench_pro/check_history.py tmp/runs/<run_dir>
"""
import glob
import json
import re
import sys
from pathlib import Path

EV = re.compile(r"<<<EVENT>>>(.*?)<<</EVENT>>>", re.S)


def orphans(messages):
    out, open_ids = [], set()
    for i, m in enumerate(messages):
        role = m.get("role")
        if role == "assistant":
            open_ids = {t.get("id") for t in (m.get("tool_calls") or [])}
        elif role == "tool":
            if m.get("tool_call_id") not in open_ids:
                out.append(i)
        else:
            open_ids = set()
    return out


def main(run_dir):
    tot_req = bad_req = bad_steps = 0
    per_inst = {}
    for f in sorted(glob.glob(str(Path(run_dir) / "*_agent_events.log"))):
        iid = Path(f).name.replace("_agent_events.log", "")
        n_bad = n_err = 0
        for m in EV.finditer(open(f, errors="replace").read()):
            try:
                e = json.loads(m.group(1))
            except Exception:
                continue
            if e.get("type") == "messages_start":
                tot_req += 1
                if orphans(e["data"].get("messages") or []):
                    n_bad += 1
            elif e.get("type") == "step_end" and "BadRequestError" in str(e["data"].get("error", "")):
                n_err += 1
        bad_req += n_bad
        bad_steps += n_err
        if n_bad or n_err:
            per_inst[iid] = (n_bad, n_err)
    print(f"requests scanned: {tot_req} | requests with orphan tool msgs: {bad_req} | steps failed with BadRequest: {bad_steps}")
    for iid, (b, e) in sorted(per_inst.items(), key=lambda x: -x[1][0]):
        print(f"  {iid[9:60]}  orphan_requests={b} badrequest_steps={e}")


if __name__ == "__main__":
    main(sys.argv[1])
