"""Score specs against an agent run on the BUILD set: replay each trial's patch through its spec's probes and compare
the probe verdicts with the hidden-test outcome.

  caught       the trial failed the hidden tests and >= 1 probe (or the regression check) reports a violation
  missed       the trial failed and nothing fired
  false alarm  the trial passed the hidden tests but >= 1 probe fired (the probe is stricter than the benchmark)
  quiet        the trial passed and nothing fired

Violations are split by requirement kind, because the guard may treat explicit / implied / ambiguous differently.

Usage:
  .venv-pier/bin/python -I experiments/DeepSWE/guards/tools/replay_report.py <job_dir> <subset.txt> [--run] [--label L]
--run first replays every trial whose task has a spec and no replay_<label>.json yet (validate_spec.py --patch).
Never use this on held-out tasks before their guarded run is finished.
"""

import argparse
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
SPECS = pathlib.Path(os.environ.get("GUARD_SPECS_ROOT") or ROOT / "experiments/DeepSWE/guards/specs")  # GUARD_SPECS_ROOT overrides (e.g. a frozen spec set)


def trials(job: pathlib.Path) -> dict[str, pathlib.Path]:
    out = {}
    for d in sorted(job.iterdir()):
        r = d / "result.json"
        if d.is_dir() and r.exists():
            name = json.loads(r.read_text()).get("task_name") or d.name.rsplit("__", 1)[0]
            out[name.split("/")[-1]] = d
    return out


def reward(trial: pathlib.Path):
    try:
        return json.loads((trial / "verifier/reward.json").read_text()).get("reward")
    except Exception:  # noqa: BLE001
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("job", type=pathlib.Path)
    ap.add_argument("subset", type=pathlib.Path)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--label", default=None)
    a = ap.parse_args()
    label = a.label or a.job.name
    want = [l.strip() for l in a.subset.read_text().splitlines() if l.strip()]
    tr = trials(a.job)
    rows = []
    for task in want:
        t = next((v for k, v in tr.items() if task.startswith(k) or k.startswith(task[:32])), None)
        spec = SPECS / task / "spec.json"
        rep = ROOT / "tmp/guard_out" / task / f"replay_{label}.json"
        if t is None or not spec.exists():
            rows.append((task, None, None, "no spec" if t else "no trial"))
            continue
        if a.run and not rep.exists():
            patch = t / "artifacts/model.patch"
            subprocess.run([sys.executable, "-I", str(ROOT / "experiments/DeepSWE/guards/tools/validate_spec.py"),
                            task, "--patch", str(patch), "--label", label], stdout=subprocess.DEVNULL)
        if not rep.exists():
            rows.append((task, reward(t), None, "not replayed"))
            continue
        rows.append((task, reward(t), json.loads(rep.read_text()), ""))

    print(f"{'task':48s} {'hidden':>6s}  {'outcome':12s} {'expl':>4s} {'impl':>4s} {'amb':>4s} {'lost':>4s} {'noinfo':>6s}  fired")
    tally = {"caught": 0, "missed": 0, "false alarm": 0, "quiet": 0}
    for task, rew, rep, note in rows:
        if rep is None:
            print(f"{task[:48]:48s} {str(rew):>6s}  ({note})")
            continue
        fired = {k: [rid for rid, p in rep["probes"].items() if p["verdict"] == "VIOLATED" and p["kind"] == k]
                 for k in ("explicit", "implied", "ambiguous")}
        noinfo = sum(1 for p in rep["probes"].values() if p["verdict"] == "NO_INFO")
        lost = len(rep.get("lost_tests") or [])
        any_fire = any(fired.values()) or lost > 0
        outcome = ("caught" if any_fire else "missed") if rew == 0 else ("false alarm" if any_fire else "quiet")
        tally[outcome] += 1
        names = ",".join(fired["explicit"] + fired["implied"] + fired["ambiguous"]) + (f" +{lost} lost tests" if lost else "")
        print(f"{task[:48]:48s} {str(rew):>6s}  {outcome:12s} {len(fired['explicit']):>4d} {len(fired['implied']):>4d} "
              f"{len(fired['ambiguous']):>4d} {lost:>4d} {noinfo:>6d}  {names[:60]}")
    print()
    print("  ".join(f"{k}: {v}" for k, v in tally.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
