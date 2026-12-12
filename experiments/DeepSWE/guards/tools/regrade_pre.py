"""Grade pre-refusal patches with the benchmark's own grader (evaluation only, no model calls).

Reads tmp/traj_replay/<job>/<task>/ (replay_traj.py). For every faithful replay whose pre-refusal patch differs from the
final patch, writes a copy of the task with solution/solution.patch = pre.patch under tmp/regrade/<job>/tasks/ and runs
Pier's oracle agent on it (job tmp/runs/deepswe/regrade_<job>): solve.sh applies and commits the patch, the verifier
grades it exactly like an agent's submission. --which final does the same with the final patch (grader-flakiness check).

Usage: regrade_pre.py <job_name> [<job_name> ...] [-n 1] [--which pre|final] [--rep TAG] [--only-tasks file] [--report]
  --report only prints the paired table: reward at the refusal vs final reward, per refused trial.
"""
import argparse, json, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
RUNS = ROOT / "tmp/runs/deepswe"


def rewards(job: pathlib.Path) -> dict:
    out = {}
    if job.is_dir():
        for d in job.iterdir():
            if (d / "result.json").is_file():
                try:
                    r = json.loads((d / "verifier/reward.json").read_text()).get("reward")
                except Exception:  # noqa: BLE001
                    r = None
                out[json.loads((d / "result.json").read_text())["task_name"].split("/")[-1]] = r
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="+"); ap.add_argument("-n", default="1")
    ap.add_argument("--which", choices=["pre", "final"], default="pre")
    ap.add_argument("--rep", default="", help="repeat tag, e.g. r2: grade again in a separate job (flakiness check); prints those rewards only")
    ap.add_argument("--only-tasks", type=pathlib.Path); ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    only = set(a.only_tasks.read_text().split()) if a.only_tasks else None
    suffix = ("" if a.which == "pre" else "_final") + (f"_{a.rep}" if a.rep else "")
    for job in a.jobs:
        rows = [json.loads(p.read_text()) for p in sorted((ROOT / "tmp/traj_replay" / job).glob("*/replay.json"))]
        if not a.report:
            troot = ROOT / "tmp/regrade" / (job + suffix) / "tasks"
            inc = []
            for r in rows:
                t, src = r["task"], ROOT / "tmp/traj_replay" / job / r["task"] / f"{a.which}.patch"
                if (only and t not in only) or not r["final_matches_graded"] or r["pre_equals_final"] or not src.is_file() or src.stat().st_size == 0:
                    continue
                if not (troot / t).exists():
                    shutil.copytree(ROOT / "data/deep-swe/tasks" / t, troot / t)
                shutil.copy(src, troot / t / "solution/solution.patch")
                inc += ["-i", t]
            if inc:
                print(f"{job}: grading {len(inc) // 2} {a.which} patches", flush=True)
                subprocess.run([str(ROOT / ".venv-pier/bin/pier"), "run", "-p", str(troot), *inc, "--agent", "oracle", "-n", a.n, "-y", "-q",
                                "-o", str(RUNS), "--job-name", f"regrade_{job}{suffix}"], cwd=ROOT)
        if a.rep or a.which == "final":
            print(f"regrade_{job}{suffix}:", rewards(RUNS / f"regrade_{job}{suffix}")); continue
        fin, pre = rewards(RUNS / job), rewards(RUNS / f"regrade_{job}")
        tab = {}
        for r in rows:
            t = r["task"]; f = fin.get(t)
            src = ROOT / "tmp/traj_replay" / job / t / "pre.patch"
            p = ("?" if not r["final_matches_graded"] else f if r["pre_equals_final"] else
                 0 if src.is_file() and src.stat().st_size == 0 else pre.get(t, "ungraded"))
            k = f"{p}->{f}"; tab[k] = tab.get(k, 0) + 1
            print(f"  {job:28s} {t:50s} at refusal {p}  final {f}  {'patch unchanged' if r['pre_equals_final'] else ''}{'' if r['final_matches_graded'] else 'DIVERGED replay'}")
        print(f"{job}: " + "  ".join(f"{k}: {v}" for k, v in sorted(tab.items())))
    print("REGRADE_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
