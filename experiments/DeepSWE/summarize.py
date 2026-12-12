"""Summarize one or more Pier job directories (DeepSWE runs).

For each trial: task, reward, F2P/P2P pass counts, steps, cost, wall time and any
exception. Tasks with several trials (several attempts or jobs) are shown per trial
and counted as mean reward per task. Prints a Wilson 95% CI on the per-trial
resolve rate.

Usage:
  .venv-pier/bin/python -I experiments/DeepSWE/summarize.py tmp/runs/deepswe/<job> [...]
      [--subset experiments/DeepSWE/subsets/dev24.txt] [--json out.json]
"""

import argparse
import collections
import datetime as dt
import json
import math
import pathlib


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def minutes(a: str | None, b: str | None) -> float | None:
    if not a or not b:
        return None
    f = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (f(b) - f(a)).total_seconds() / 60


def load_trials(job: pathlib.Path) -> list[dict]:
    rows = []
    for rp in sorted(job.glob("*/result.json")):
        r = json.loads(rp.read_text())
        task = pathlib.Path(r["task_id"]["path"]).name if r.get("task_id") else r["task_name"]
        rew = (r.get("verifier_result") or {}).get("rewards") or {}
        exc = r.get("exception_info")
        ar = r.get("agent_result") or {}
        rows.append(
            dict(
                job=job.name,
                trial=r["trial_name"],
                task=task,
                agent=(r.get("agent_info") or {}).get("name"),
                model=((r.get("agent_info") or {}).get("model_info") or {}).get("name"),
                reward=rew.get("reward"),
                f2p=f"{rew.get('f2p_passed', '?')}/{rew.get('f2p_total', '?')}",
                p2p=f"{rew.get('p2p_passed', '?')}/{rew.get('p2p_total', '?')}",
                steps=r.get("n_agent_steps") or ar.get("n_agent_steps"),
                cost=ar.get("cost_usd"),
                agent_min=minutes((r.get("agent_execution") or {}).get("started_at"),
                                  (r.get("agent_execution") or {}).get("finished_at")),
                total_min=minutes(r.get("started_at"), r.get("finished_at")),
                exception=(exc or {}).get("exception_type") if exc else None,
                exception_msg=((exc or {}).get("exception_message") or "")[:160] if exc else None,
            )
        )
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="+", type=pathlib.Path)
    ap.add_argument("--subset", type=pathlib.Path)
    ap.add_argument("--json", type=pathlib.Path)
    args = ap.parse_args()

    rows = [row for j in args.jobs for row in load_trials(j)]
    if args.subset:
        want = {l.strip() for l in args.subset.read_text().splitlines() if l.strip()}
        missing = sorted(want - {r["task"] for r in rows})
        if missing:
            print(f"!! {len(missing)} subset tasks have no trial: {missing}")

    print(f"{'task':52s} {'agent':14s} {'rew':>4s} {'F2P':>9s} {'P2P':>9s} {'steps':>5s} {'cost':>6s} {'min':>6s}  exception")
    for r in sorted(rows, key=lambda r: (r["task"], r["job"], r["trial"])):
        cost = f"{r['cost']:.2f}" if isinstance(r["cost"], (int, float)) else "-"
        mins = f"{r['total_min']:.1f}" if r["total_min"] is not None else "-"
        rew = "-" if r["reward"] is None else f"{r['reward']:g}"
        exc = f"{r['exception']}: {r['exception_msg']}" if r["exception"] else ""
        print(f"{r['task'][:52]:52s} {str(r['agent'])[:14]:14s} {rew:>4s} {r['f2p']:>9s} {r['p2p']:>9s} {str(r['steps'] or '-'):>5s} {cost:>6s} {mins:>6s}  {exc}")

    graded = [r for r in rows if r["reward"] is not None]
    k = sum(1 for r in graded if r["reward"] == 1)
    lo, hi = wilson(k, len(graded))
    n_exc = sum(1 for r in rows if r["exception"])
    print()
    print(f"trials: {len(rows)}  graded: {len(graded)}  resolved: {k}  "
          f"rate: {k / max(len(graded), 1):.1%}  (95% CI {lo:.0%}-{hi:.0%})  exceptions: {n_exc}")
    by_task = collections.defaultdict(list)
    for r in graded:
        by_task[r["task"]].append(r["reward"] == 1)
    if any(len(v) > 1 for v in by_task.values()):
        per_task = sum(sum(v) / len(v) for v in by_task.values()) / len(by_task)
        print(f"tasks: {len(by_task)}  mean per-task resolve rate: {per_task:.1%}")
    costs = [r["cost"] for r in rows if isinstance(r["cost"], (int, float))]
    if costs:
        print(f"cost: total ${sum(costs):.2f}  mean ${sum(costs) / len(costs):.2f}/trial")

    if args.json:
        args.json.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
