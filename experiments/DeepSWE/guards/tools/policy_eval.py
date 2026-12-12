"""Evaluate the Lean guard policies on replayed BUILD-set trials (offline; never on held-out tasks before their guarded
run is finished).

For every task in <subset> that has a spec and a replay (tmp/guard_out/<task>/replay_<label>.json, made by
replay_report.py --run / validate_spec.py --patch), build the same input the gate gives the Lean decision procedure
at submission time, run guard_decide for each policy, and compare with the hidden-test outcome:

  refuse on a failed trial  = TP (the guard would have intervened where intervention was needed)
  refuse on a passed trial  = FP (a false alarm: the control arm shows refusals alone cost ~25 points)

Usage:
  .venv-pier/bin/python -I experiments/DeepSWE/guards/tools/policy_eval.py <job_dir> <subset.txt> [--label L] [-v]
      [--gate v1|v2]
--gate v2 applies the gate-v2 regression handling afterwards: normalized test IDs (tools/testids.py) and the spec's
regression.expected_changes. A replay made before 16:05 on 12-09 has no `passed_now` list; for those a lost test
counts as renamed (not lost) when its ID changes under normalization, i.e. contains a date/address/number. The v2
confirm re-run (flake filter) cannot be replayed offline.
"""

import argparse
import json
import os
import pathlib
import platform
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
SPECS = pathlib.Path(os.environ.get("GUARD_SPECS_ROOT") or ROOT / "experiments/DeepSWE/guards/specs")  # GUARD_SPECS_ROOT overrides (e.g. a frozen spec set)
LEAN_BUILD = ROOT / "experiments/DeepSWE/guards/lean/build"
POLICIES = ["explicit_only", "default", "strict"]


def binary() -> pathlib.Path:
    return LEAN_BUILD / ("guard_decide_darwin" if platform.system() == "Darwin" else "guard_decide")


def find_trial(job: pathlib.Path, task: str):
    for d in sorted(job.iterdir()):
        if d.is_dir() and (d / "result.json").exists() and (task.startswith(d.name.rsplit("__", 1)[0])
                                                            or d.name.rsplit("__", 1)[0].startswith(task[:32])):
            return d
    return None


def reward(trial: pathlib.Path):
    try:
        return json.loads((trial / "verifier/reward.json").read_text()).get("reward")
    except Exception:  # noqa: BLE001
        return None


def lost_v2(spec: dict, rep: dict) -> list[str]:
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import testids
    lost = rep.get("lost_tests") or []
    ec = (spec.get("regression") or {}).get("expected_changes") or []
    if rep.get("passed_now") is not None:
        now = rep["passed_now"]
    else:  # older replay: treat a lost test with a volatile ID as renamed
        lost = [t for t in lost if testids.norm_test_id(t) == t.strip()]
        now = []
    blocking, _ = testids.lost_tests(lost, now, ec)
    return blocking


GATE = "v1"


def lean_input(spec: dict, rep: dict, policy: str, max_rej: int = 1) -> str:
    lines = [f"policy {policy}", "rejections 0", f"max_rejections {max_rej}"]
    lost = rep.get("lost_tests")
    if lost is not None and GATE == "v2":
        lost = lost_v2(spec, rep)
    ran = lost is not None and str(rep.get("regression_rc", "")) == "0"
    lines.append(f"regression {'ran' if ran else 'noinfo'}")
    for r in spec["requirements"]:
        if not r.get("probe"):
            continue
        p = rep["probes"].get(r["id"], {})
        o = {"HOLDS": "holds", "VIOLATED": "violated"}.get(p.get("verdict"), "noinfo")
        kind = "ambiguous" if len(r.get("interpretations") or []) >= 2 else r["kind"]  # = mswea_guard.eff_kind
        lines.append(f"req {r['id']} {kind} {r['category']} {r.get('base_expected', 'fail')} {o}")
    if ran:
        lines += [f"newfail {t}" for t in lost]
    return "\n".join(lines) + "\n"


def decide(inp: str) -> list[str]:
    p = subprocess.run([str(binary())], input=inp, capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        raise RuntimeError(p.stderr)
    return p.stdout.splitlines()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("job", type=pathlib.Path)
    ap.add_argument("subset", type=pathlib.Path)
    ap.add_argument("--label", default=None)
    ap.add_argument("-v", action="store_true")
    ap.add_argument("--gate", choices=["v1", "v2"], default="v1")
    a = ap.parse_args()
    global GATE
    GATE = a.gate
    label = a.label or a.job.name
    tasks = [l.strip() for l in a.subset.read_text().splitlines() if l.strip()]
    tally = {p: {"TP": 0, "FN": 0, "FP": 0, "TN": 0} for p in POLICIES}
    print(f"{'task':44s} {'hidden':>6s}  " + "  ".join(f"{p:>13s}" for p in POLICIES) + "  blocking reasons (default)")
    for task in tasks:
        spec_p = SPECS / task / "spec.json"
        rep_p = ROOT / "tmp/guard_out" / task / f"replay_{label}.json"
        t = find_trial(a.job, task)
        if not spec_p.exists() or not rep_p.exists() or t is None:
            continue
        spec, rep, rew = json.loads(spec_p.read_text()), json.loads(rep_p.read_text()), reward(t)
        if rew is None:
            continue
        cells, why = [], ""
        for pol in POLICIES:
            out = decide(lean_input(spec, rep, pol))
            refuse = out[0].startswith("DECISION refuse")
            key = ("TP" if refuse else "FN") if rew == 0 else ("FP" if refuse else "TN")
            tally[pol][key] += 1
            cells.append(f"{'REFUSE' if refuse else 'accept'}({key})")
            if pol == "default":
                rs = [l.split()[1] for l in out if l.startswith("REASON ")]
                ng = sum(1 for l in out if l.startswith("REGRESSION "))
                adv = [l.split()[1] for l in out if l.startswith("ADVISORY ")]
                why = ",".join(rs) + (f" +{ng} regressions" if ng else "") + (f" | adv {','.join(adv)}" if adv else "")
        print(f"{task[:44]:44s} {str(rew):>6s}  " + "  ".join(f"{c:>13s}" for c in cells) + f"  {why[:70]}")
        if a.v:
            for rid, p in rep["probes"].items():
                if p.get("verdict") == "VIOLATED":
                    print(f"      {rid} {p.get('kind')}: " + " | ".join(p.get("log_tail", "").strip().splitlines()[-3:])[:300])
    print()
    for pol in POLICIES:
        c = tally[pol]
        print(f"{pol:14s} TP {c['TP']}  FN {c['FN']}  FP {c['FP']}  TN {c['TN']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
