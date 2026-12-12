"""Check a task spec (experiments/DeepSWE/guards/specs/<task>/spec.json) and run its probes on the UNMODIFIED repo.

1. Schema check of spec.json (see guards/README.md).
2. In one fresh container of the task image (via run_in_task.py): probes/setup.sh, every probe, then regression.sh.
   Probes run from /app with GUARD_TMP (a fresh dir per probe) and GUARD_SHARED (setup outputs) set.
3. Verdict per probe, against its base_expected:
     OK          base_expected fail -> exit 1;  base_expected pass -> exit 0
     MISMATCH    the other of 0/1
     PROBE_ERROR exit 2 (probe could not evaluate), 124 (timeout) or anything else
   It also reports any change the run left in `git status` (probes must leave the repo as they found it).
4. Writes base_results.json (and regression_base_passed.txt) into the spec dir.

Usage:
  .venv-pier/bin/python -I experiments/DeepSWE/guards/tools/validate_spec.py <task> [--only R1,R3] [--no-regression]
Exit status: 0 when the schema is valid and every probe is OK, else 1.

Replay mode (evaluating a spec on the BUILD set only, never on held-out tasks before their guarded run):
  validate_spec.py <task> --patch <model.patch> --label <name>
commits the patch on a branch in the fresh container, then runs setup, probes and regression and reports, per probe,
HOLDS (exit 0) / VIOLATED (exit 1) / NO_INFO (anything else), plus base-passing tests that no longer pass.
Results go to tmp/guard_out/<task>/replay_<name>.json; the spec dir is not touched.
"""

import argparse
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
KINDS = {"explicit", "implied", "ambiguous"}
CATEGORIES = {"new_behavior", "preserve_behavior", "interface", "error_handling", "output_format", "process"}
PROBE_TIMEOUT = 300
SETUP_TIMEOUT = 900


def schema_errors(spec: dict, sdir: pathlib.Path, task: str) -> list[str]:
    errs = []
    req_top = ["task", "language", "summary", "requirements", "regression", "notes"]
    for k in req_top:
        if k not in spec:
            errs.append(f"missing top-level key '{k}'")
    if spec.get("task") != task:
        errs.append(f"task is {spec.get('task')!r}, expected {task!r}")
    if spec.get("setup") and not (sdir / spec["setup"]).is_file():
        errs.append(f"setup {spec['setup']} does not exist")
    ids = set()
    lines = (ROOT / "data/deep-swe/tasks" / task / "instruction.md").read_text().splitlines()
    for i, r in enumerate(spec.get("requirements", [])):
        rid = r.get("id", f"#{i}")
        if rid in ids:
            errs.append(f"{rid}: duplicate id")
        ids.add(rid)
        for k in ["id", "kind", "category", "source_lines", "quote", "statement", "probe"]:
            if k not in r:
                errs.append(f"{rid}: missing '{k}'")
        if r.get("kind") not in KINDS:
            errs.append(f"{rid}: kind {r.get('kind')!r} not in {sorted(KINDS)}")
        if r.get("category") not in CATEGORIES:
            errs.append(f"{rid}: category {r.get('category')!r} not in {sorted(CATEGORIES)}")
        sl = r.get("source_lines") or []
        if r.get("kind") != "implied" and not sl:
            errs.append(f"{rid}: explicit/ambiguous requirements need source_lines")
        if any((not isinstance(n, int)) or n < 1 or n > len(lines) for n in sl):
            errs.append(f"{rid}: source_lines {sl} out of range 1..{len(lines)}")
        q = (r.get("quote") or "").strip()
        if r.get("kind") != "implied" and q:
            text = " ".join(" ".join(lines).split())
            if " ".join(q.split()) not in text:
                errs.append(f"{rid}: quote is not verbatim from instruction.md")
        if r.get("kind") == "ambiguous":
            its = r.get("interpretations") or []
            if len(its) < 2 or sum(1 for x in its if x.get("recommended")) != 1:
                errs.append(f"{rid}: ambiguous needs >=2 interpretations with exactly one recommended")
        if r.get("probe"):
            if not (sdir / r["probe"]).is_file():
                errs.append(f"{rid}: probe {r['probe']} does not exist")
            if r.get("base_expected") not in {"pass", "fail"}:
                errs.append(f"{rid}: base_expected must be 'pass' or 'fail'")
        elif not r.get("no_probe_reason"):
            errs.append(f"{rid}: no probe and no no_probe_reason")
    reg = spec.get("regression") or {}
    if reg.get("script"):
        if not (sdir / reg["script"]).is_file():
            errs.append(f"regression script {reg['script']} does not exist")
        if not isinstance(reg.get("timeout_sec"), int):
            errs.append("regression.timeout_sec must be an int")
        ec = reg.get("expected_changes", [])
        if not isinstance(ec, list) or not all(isinstance(x, str) and x.strip() for x in ec):
            errs.append("regression.expected_changes must be a list of non-empty strings (globs or substrings)")
    elif not reg.get("no_regression_reason"):
        errs.append("regression: give script + timeout_sec, or no_regression_reason")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-regression", action="store_true")
    ap.add_argument("--patch", type=pathlib.Path)
    ap.add_argument("--label", default="patch")
    ap.add_argument("--reg-runs", type=int, default=3,
                    help="base validation: run regression.sh this many times; only tests passing every time are recorded")
    a = ap.parse_args()
    if a.patch:
        return replay(a)
    sdir = pathlib.Path(os.environ.get("GUARD_SPECS_ROOT") or ROOT / "experiments/DeepSWE/guards/specs").resolve() / a.task
    try:
        spec = json.loads((sdir / "spec.json").read_text())
    except Exception as e:  # noqa: BLE001
        print(f"SCHEMA: cannot read spec.json: {e}")
        return 1
    errs = schema_errors(spec, sdir, a.task)
    for e in errs:
        print(f"SCHEMA: {e}")
    only = {x for x in a.only.split(",") if x}
    probes = [r for r in spec.get("requirements", []) if r.get("probe") and (not only or r["id"] in only)]
    reg = spec.get("regression") or {}
    do_reg = bool(reg.get("script")) and not a.no_regression and not only

    sh = ["set -u", "export GUARD_SHARED=/tmp/guard/shared PYTHONDONTWRITEBYTECODE=1 CI=1",
          "mkdir -p $GUARD_SHARED /out/res && rm -rf /out/res/*",
          "git config --global --add safe.directory /app >/dev/null 2>&1",
          "git -C /app status --porcelain > /out/res/status_before.txt 2>&1"]
    if spec.get("setup"):
        sh.append(f"(cd /app && timeout {SETUP_TIMEOUT} bash /guard/{spec['setup']}) > /out/res/setup.log 2>&1;"
                  " echo $? > /out/res/setup.rc")
    for r in probes:
        rid = r["id"]
        sh.append(f"export GUARD_TMP=/tmp/guard/{rid}; mkdir -p $GUARD_TMP;"
                  f" (cd /app && timeout {PROBE_TIMEOUT} bash /guard/{r['probe']}) > /out/res/{rid}.log 2>&1;"
                  f" echo $? > /out/res/{rid}.rc")
    nreg = max(1, a.reg_runs)
    if do_reg:
        for k in range(1, nreg + 1):
            sfx = "" if k == 1 else f"_{k}"
            sh.append(f"(cd /app && timeout {int(reg['timeout_sec'])} bash /guard/{reg['script']} /out/res/regression_passed{sfx}.txt)"
                      f" > /out/res/regression{sfx}.log 2>&1; echo $? > /out/res/regression{sfx}.rc")
    sh.append("git -C /app status --porcelain > /out/res/status_after.txt 2>&1")
    total_timeout = SETUP_TIMEOUT + PROBE_TIMEOUT * len(probes) + (int(reg.get("timeout_sec", 0)) * nreg if do_reg else 0) + 300
    rc = subprocess.run([sys.executable, "-I", str(ROOT / "experiments/DeepSWE/guards/tools/run_in_task.py"), a.task,
                         "--timeout", str(total_timeout), "--", "; ".join(sh)]).returncode
    res = ROOT / "tmp/guard_out" / a.task / "res"

    def read(name: str) -> str:
        p = res / name
        return p.read_text(errors="replace") if p.exists() else ""

    ok = not errs and rc == 0
    out = {"container_rc": rc, "setup": None, "probes": {}, "regression": None, "repo_changed": None}
    if spec.get("setup"):
        src = read("setup.rc").strip()
        out["setup"] = {"rc": int(src) if src.lstrip("-").isdigit() else None, "log_tail": read("setup.log")[-1500:]}
        print(f"setup: exit {src or '?'}")
        if src != "0":
            ok = False
            print("  " + read("setup.log")[-1500:].replace("\n", "\n  "))
    print(f"{'id':6s} {'kind':9s} {'expect':6s} {'exit':>4s}  verdict")
    for r in probes:
        rid = r["id"]
        s = read(f"{rid}.rc").strip()
        code = int(s) if s.lstrip("-").isdigit() else None
        want = 1 if r["base_expected"] == "fail" else 0
        verdict = "OK" if code == want else ("MISMATCH" if code in (0, 1) else "PROBE_ERROR")
        # spec v2: a probe exits 2 when it cannot build its scenario (on base, usually because the feature is missing);
        # "fail" on base then means "does not hold" (exit 1 or 2). The positive check is the mock replay (exit 0).
        if spec.get("version") == 2 and r["base_expected"] == "fail" and code == 2:
            verdict = "OK"
        ok &= verdict == "OK"
        log = read(f"{rid}.log")
        out["probes"][rid] = {"rc": code, "base_expected": r["base_expected"], "verdict": verdict, "log_tail": log[-1500:]}
        print(f"{rid:6s} {r['kind']:9s} {r['base_expected']:6s} {str(code):>4s}  {verdict}")
        tail = "\n".join(log.strip().splitlines()[-6:])
        if tail:
            print("        " + tail.replace("\n", "\n        "))
    if do_reg:
        s = read("regression.rc").strip()
        passed = [l for l in read("regression_passed.txt").splitlines() if l.strip()]
        n_first = len(set(passed))
        for k in range(2, nreg + 1):
            if read(f"regression_{k}.rc").strip() == "0":
                passed = sorted(set(passed) & {l for l in read(f"regression_passed_{k}.txt").splitlines() if l.strip()})
        if nreg > 1:
            print(f"regression: {n_first} passing in run 1; {n_first - len(set(passed))} dropped as flaky over {nreg} runs")
        out["regression"] = {"rc": int(s) if s.lstrip("-").isdigit() else None, "n_passed": len(passed),
                             "log_tail": read("regression.log")[-1500:]}
        print(f"regression: exit {s or '?'}, {len(passed)} passing tests recorded")
        if s != "0" or not passed:
            ok = False
            print("  " + read("regression.log")[-1500:].replace("\n", "\n  "))
        (sdir / "regression_base_passed.txt").write_text("\n".join(sorted(set(passed))) + ("\n" if passed else ""))
    before, after = read("status_before.txt"), read("status_after.txt")
    out["repo_changed"] = before != after
    if before != after:
        ok = False
        print("REPO CHANGED by the run (probes must clean up after themselves):")
        print("  before: " + (before.strip() or "(clean)") + "\n  after:  " + after.strip().replace("\n", "\n          "))
    if not only:
        (sdir / "base_results.json").write_text(json.dumps(out, indent=1))
    print("VALIDATION " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def replay(a) -> int:
    sdir = pathlib.Path(os.environ.get("GUARD_SPECS_ROOT") or ROOT / "experiments/DeepSWE/guards/specs").resolve() / a.task
    spec = json.loads((sdir / "spec.json").read_text())
    outdir = ROOT / "tmp/guard_out" / a.task
    # One work dir per label: two replays of the same task with different labels may run at the same time
    # (fixed 2026-12-09 16:05; before, all replays of a task shared tmp/guard_out/<task>/res and replay.patch).
    work = outdir / f"replay_{a.label}"
    work.mkdir(parents=True, exist_ok=True)
    (work / "replay.patch").write_bytes(a.patch.read_bytes())
    probes = [r for r in spec["requirements"] if r.get("probe")]
    reg = spec.get("regression") or {}
    do_reg = bool(reg.get("script")) and not a.no_regression
    sh = ["set -u", "export GUARD_SHARED=/tmp/guard/shared PYTHONDONTWRITEBYTECODE=1 CI=1",
          "mkdir -p $GUARD_SHARED /out/res && rm -rf /out/res/*",
          "git config --global --add safe.directory /app >/dev/null 2>&1",
          "cd /app && git checkout -q -b guard_replay && git apply --whitespace=nowarn /out/replay.patch"
          " > /out/res/apply.log 2>&1; echo $? > /out/res/apply.rc",
          "cd /app && git add -A && git -c user.email=r@r -c user.name=replay commit -qm replay >> /out/res/apply.log 2>&1"]
    if spec.get("setup"):
        sh.append(f"(cd /app && timeout {SETUP_TIMEOUT} bash /guard/{spec['setup']}) > /out/res/setup.log 2>&1;"
                  " echo $? > /out/res/setup.rc")
    for r in probes:
        rid = r["id"]
        sh.append(f"export GUARD_TMP=/tmp/guard/{rid}; mkdir -p $GUARD_TMP;"
                  f" (cd /app && timeout {PROBE_TIMEOUT} bash /guard/{r['probe']}) > /out/res/{rid}.log 2>&1;"
                  f" echo $? > /out/res/{rid}.rc")
    if do_reg:
        sh.append(f"(cd /app && timeout {int(reg['timeout_sec'])} bash /guard/{reg['script']} /out/res/regression_passed.txt)"
                  " > /out/res/regression.log 2>&1; echo $? > /out/res/regression.rc")
    total = SETUP_TIMEOUT + PROBE_TIMEOUT * len(probes) + (int(reg.get("timeout_sec", 0)) if do_reg else 0) + 300
    subprocess.run([sys.executable, "-I", str(ROOT / "experiments/DeepSWE/guards/tools/run_in_task.py"), a.task,
                    "--timeout", str(total), "--out", str(work), "--", "; ".join(sh)])
    res = work / "res"

    def read(name: str) -> str:
        p = res / name
        return p.read_text(errors="replace") if p.exists() else ""

    out = {"label": a.label, "patch": str(a.patch), "apply_rc": read("apply.rc").strip(), "probes": {}, "lost_tests": None}
    print(f"patch apply: exit {out['apply_rc']}")
    if out["apply_rc"] != "0":
        print(read("apply.log")[-1500:])
    if spec.get("setup"):
        print(f"setup: exit {read('setup.rc').strip()}")
    print(f"{'id':6s} {'kind':9s} {'category':17s} {'exit':>4s}  verdict")
    for r in probes:
        rid = r["id"]
        s = read(f"{rid}.rc").strip()
        code = int(s) if s.lstrip("-").isdigit() else None
        verdict = {0: "HOLDS", 1: "VIOLATED"}.get(code, "NO_INFO")
        log = read(f"{rid}.log")
        out["probes"][rid] = {"rc": code, "verdict": verdict, "kind": r["kind"], "log_tail": log[-1500:]}
        print(f"{rid:6s} {r['kind']:9s} {r['category']:17s} {str(code):>4s}  {verdict}")
        if verdict != "HOLDS":
            tail = "\n".join(log.strip().splitlines()[-4:])
            if tail:
                print("        " + tail.replace("\n", "\n        "))
    if do_reg:
        base = {l for l in (sdir / "regression_base_passed.txt").read_text().splitlines() if l.strip()}
        now = {l for l in read("regression_passed.txt").splitlines() if l.strip()}
        lost = sorted(base - now)
        out["lost_tests"] = lost
        out["passed_now"] = sorted(now)  # lets gate-v2 analysis normalize IDs afterwards
        out["regression_rc"] = read("regression.rc").strip()
        print(f"regression: exit {out['regression_rc']}, {len(now)} passing; {len(lost)} base-passing tests no longer pass")
        for t in lost[:15]:
            print(f"        lost: {t}")
    (outdir / f"replay_{a.label}.json").write_text(json.dumps(out, indent=1))
    if a.label == "mock":
        # spec v2 positive control: every probe must hold on the spec writer's mock implementation, and (v2.1) every
        # existing test lost on the mock must be declared in regression.expected_changes (or the mock fixed)
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import testids
        verdicts = {rid: v["verdict"] for rid, v in out["probes"].items()}
        undeclared = None
        if out.get("lost_tests") is not None and out.get("regression_rc") == "0":
            undeclared, _ = testids.lost_tests(out["lost_tests"], out.get("passed_now") or [],
                                               reg.get("expected_changes") or [])
        ok = out["apply_rc"] == "0" and all(v == "HOLDS" for v in verdicts.values()) and not undeclared
        (sdir / "mock_results.json").write_text(json.dumps({"apply_rc": out["apply_rc"], "verdicts": verdicts,
                                                            "regression_checked": undeclared is not None,
                                                            "undeclared_lost": undeclared or [], "pass": ok}, indent=1))
        bad = [k for k, v in verdicts.items() if v != "HOLDS"]
        print("MOCK " + ("PASS" if ok else "FAIL: " + ", ".join(bad + [f"lost {t}" for t in (undeclared or [])])))
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
