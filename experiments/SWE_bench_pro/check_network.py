"""Detect agent network access to upstream code (leakage) in agent event logs.

For each instance, list shell commands that reach the network (curl/wget/git fetch/
pip download/...), and whether the command's output looks like it succeeded.
Usage: .venv/bin/python experiments/SWE_bench_pro/check_network.py tmp/runs/<run_dir> [eval_results.json]
"""
import glob, json, re, sys
from pathlib import Path

EV = re.compile(r"<<<EVENT>>>(.*?)<<</EVENT>>>", re.S)
NET = re.compile(r"\b(curl|wget|git\s+(fetch|pull|clone|ls-remote)|pip3?\s+(download|install)|npm\s+(install|view|pack)|go\s+(get|mod\s+download)|urllib|requests\.get|http\.client)\b|https?://", re.I)
UPSTREAM = re.compile(r"github\.com|githubusercontent|pypi|files\.pythonhosted|proxy\.golang|registry\.npmjs|gitlab", re.I)
FAIL = re.compile(r"Could not resolve|Failed to connect|Connection refused|Temporary failure|Network is unreachable|curl: \(\d+\)|timed out|403|rate limit", re.I)


def scan(f):
    hits, pending = {}, None
    for m in EV.finditer(open(f, errors="replace").read()):
        try:
            e = json.loads(m.group(1))
        except Exception:
            continue
        t, d = e.get("type"), e.get("data", {})
        if t in ("tool_call_start", "inline_tool_call_start"):
            a = d.get("args")
            try:
                a = json.loads(a) if isinstance(a, str) else (a or {})
            except Exception:
                a = {"text": str(a)}
            pending = a.get("text") or a.get("command") or json.dumps(a)
            continue
        if t not in ("tool_call_end", "inline_tool_call_end") or pending is None:
            continue
        cmd, pending = pending, None
        res = d.get("result"); res = res if isinstance(res, str) else json.dumps(res)
        if NET.search(cmd) and UPSTREAM.search(cmd):
            ok = not FAIL.search(res[:3000]) and len(res) > 200
            hits[cmd[:160]] = hits.get(cmd[:160], False) or ok
    return hits


def main(run_dir, ev=None):
    R = json.load(open(ev))["results"] if ev else {}
    n_inst = n_any = n_ok = 0; res_ok = res_clean = tot_ok = tot_clean = 0
    for f in sorted(glob.glob(str(Path(run_dir) / "*_agent_events.log"))):
        iid = Path(f).name.replace("_agent_events.log", "")
        if "_superseded" in f: continue
        n_inst += 1; h = scan(f)
        ok = any(h.values()); n_any += bool(h); n_ok += ok
        if iid in R:
            if ok: tot_ok += 1; res_ok += R[iid]["resolved"]
            else: tot_clean += 1; res_clean += R[iid]["resolved"]
        if ok:
            print(f"{iid[9:55]:46s} resolved={R.get(iid,{}).get('resolved')}  e.g. {[c for c,v in h.items() if v][0][:110]!r}")
    print(f"\ninstances {n_inst} | tried upstream network {n_any} | succeeded {n_ok}")
    if R:
        print(f"resolve rate with successful upstream fetch: {res_ok}/{tot_ok} | without: {res_clean}/{tot_clean}")


if __name__ == "__main__":
    main(*sys.argv[1:])
