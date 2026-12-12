"""Per-task comparison of the ho24 arms: baseline (no gate), control (generic refusal), guarded (spec probes + Lean).

Usage: .venv-pier/bin/python -I experiments/DeepSWE/guards/tools/compare_arms.py [--csv out.csv]
Guarded trials are collected from every tmp/runs/deepswe/ho24_dsflash_guard_b*/ job.
"""

import argparse
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[4]
RUNS = ROOT / "tmp/runs/deepswe"
TASKS = [l.strip() for l in (ROOT / "experiments/DeepSWE/subsets/ho24.txt").read_text().splitlines() if l.strip()]


def trials(job: pathlib.Path) -> dict:
    out = {}
    for d in sorted(job.iterdir()) if job.is_dir() else []:
        if d.is_dir() and (d / "result.json").exists():
            out[d.name.rsplit("__", 1)[0]] = d
    return out


def find(tr: dict, task: str):
    for k, v in tr.items():
        if task.startswith(k) or k.startswith(task[:32]):
            return v
    return None


def reward(t):
    if t is None:
        return None
    try:
        return json.loads((t / "verifier/reward.json").read_text()).get("reward")
    except Exception:  # noqa: BLE001
        return None


def events(t):
    f = None if t is None else t / "agent/guard_events.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines()] if f and f.exists() else []


def steps_cost(t):
    try:
        tr = json.loads((t / "agent/mini-swe-agent.trajectory.json").read_text())
        info = tr.get("info", {})
        return info.get("model_stats", {}).get("api_calls"), info.get("model_stats", {}).get("instance_cost")
    except Exception:  # noqa: BLE001
        return None, None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=pathlib.Path)
    a = ap.parse_args()
    base, ctrl = trials(RUNS / "ho24_dsflash_r1"), trials(RUNS / "ho24_dsflash_control")
    guard = {}
    for j in sorted(RUNS.glob("ho24_dsflash_guard_b*")):
        guard.update(trials(j))
    rows = []
    for task in TASKS:
        b, c, g = find(base, task), find(ctrl, task), find(guard, task)
        ev = events(g)
        first = next((e for e in ev if e.get("event") in ("refused", "accepted")), {})
        po = first.get("probe_outcomes", {})
        reasons = [l.split()[1] for l in first.get("lean_output", []) if l.startswith("REASON ")]
        nreg = sum(1 for l in first.get("lean_output", []) if l.startswith("REGRESSION "))
        rows.append({
            "task": task, "baseline": reward(b), "control": reward(c), "guarded": reward(g),
            "guard_first": first.get("event", "-") if g else "not run",
            "guard_reasons": ",".join(reasons) + (f"+{nreg}reg" if nreg else ""),
            "n_probes": len(po), "n_violated": sum(v == "violated" for v in po.values()),
            "n_noinfo": sum(v == "noinfo" for v in po.values()),
            "check_s": first.get("check_seconds"), "guard_error": first.get("guard_error", ""),
            "g_steps": steps_cost(g)[0] if g else None,
        })
    hdr = f"{'task':46s} {'base':>4s} {'ctrl':>4s} {'guard':>5s}  {'gate':9s} {'viol/noinfo/n':>13s} {'secs':>6s}  reasons"
    print(hdr)
    for r in rows:
        f = lambda x: "-" if x is None else str(int(x))  # noqa: E731
        print(f"{r['task'][:46]:46s} {f(r['baseline']):>4s} {f(r['control']):>4s} {f(r['guarded']):>5s}  "
              f"{r['guard_first']:9s} {r['n_violated']:>4d}/{r['n_noinfo']:>3d}/{r['n_probes']:>3d} "
              f"{str(r['check_s']):>6s}  {r['guard_reasons'][:40]} {r['guard_error'][:40]}")
    done = [r for r in rows if r["guarded"] is not None]
    for arm in ("baseline", "control", "guarded"):
        v = [r[arm] for r in done if r[arm] is not None]
        print(f"{arm:9s} on the {len(done)} tasks with a guarded result: {int(sum(v))}/{len(v)}")
    ref = [r for r in done if r["guard_first"] == "refused"]
    print(f"guard refused on {len(ref)} of {len(done)}; among refused: baseline {sum(int(r['baseline'] or 0) for r in ref)}"
          f"/{len(ref)}, control {sum(int(r['control'] or 0) for r in ref)}/{len(ref)}, "
          f"guarded {sum(int(r['guarded'] or 0) for r in ref)}/{len(ref)}")
    acc = [r for r in done if r["guard_first"] == "accepted"]
    print(f"guard accepted at once on {len(acc)}; among them: baseline {sum(int(r['baseline'] or 0) for r in acc)}"
          f"/{len(acc)}, control {sum(int(r['control'] or 0) for r in acc)}/{len(acc)}, "
          f"guarded {sum(int(r['guarded'] or 0) for r in acc)}/{len(acc)}")
    if a.csv:
        with a.csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
