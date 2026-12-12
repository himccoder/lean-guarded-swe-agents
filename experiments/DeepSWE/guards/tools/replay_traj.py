"""Reconstruct the patch an agent had at its REFUSED first submission (evaluation only, no model calls).

The gate does not store the pre-refusal patch. This tool replays the trial's recorded bash commands in a fresh
container of the task's image (no network, as in the agent run), with mini-swe-agent's own execution rule (/bin/sh -c,
per-command timeout from the trajectory's config), and takes the graded diff (`git diff --binary <base> HEAD`, the
task's verifier.collect command) twice:
  pre.patch    at the first refusal
  final.patch  at the end; it must equal the trial's graded artifacts/model.patch, otherwise the replay is not faithful
               (time- or randomness-dependent commands) and the trial is reported as `diverged`.
Output: tmp/traj_replay/<job>/<task>/{pre,final}.patch + replay.json. Trials without a refusal are skipped
(their pre-gate patch IS the final patch).

Usage: .venv-pier/bin/python -I experiments/DeepSWE/guards/tools/replay_traj.py <job_dir> [<job_dir> ...] [--only TASK]
"""
import argparse, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time, tomllib

ROOT = pathlib.Path(__file__).resolve().parents[4]
REFUSED = "SUBMISSION NOT ACCEPTED YET"
DRIVER = r'''
set -u
export PAGER=cat MANPAGER=cat LESS=-R PIP_PROGRESS_BAR=off TQDM_DISABLE=1
git config --global --add safe.directory /app
snap() { (cd /app && git diff --binary "$BASE" HEAD > "/out/$1.patch"); }
i=0
while [ $i -lt $N ]; do
  i=$((i + 1)); f=$(printf '/out/cmds/%04d.sh' $i)
  s=$(date +%s)
  (cd /app; exec timeout -k 5 "$TMO" /bin/sh -c "$(cat "$f")") > "/out/outs/$(basename "$f" .sh).txt" 2>&1 < /dev/null
  echo "$i $? $(( $(date +%s) - s ))" >> /out/rc.txt
  [ $i -eq $CUT ] && snap pre
done
snap final
echo DRIVER_DONE
'''


def content(m):
    c = m.get("content")
    return c if isinstance(c, str) else json.dumps(c)


def commands(traj: dict):
    """[(command, recorded rc or None)], index (1-based) of the command whose submission was first refused."""
    cmds, cut = [], None
    res = {m.get("tool_call_id"): m for m in traj["messages"] if m.get("role") == "tool"}
    for m in traj["messages"]:
        if m.get("role") != "assistant":
            continue
        for a in (m.get("extra") or {}).get("actions") or []:
            r = res.get(a.get("tool_call_id"))
            cmds.append((a["command"], ((r or {}).get("extra") or {}).get("returncode")))
            if cut is None and r is not None and REFUSED in content(r):
                cut = len(cmds)
    return cmds, cut


def norm(p: pathlib.Path) -> str:
    """Patch hash without the abbreviated blob ids (their length depends on the object count)."""
    return hashlib.sha256(re.sub(rb"(?m)^index [0-9a-f]+\.\.[0-9a-f]+", b"index", p.read_bytes())).hexdigest() if p.is_file() else ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="+", type=pathlib.Path)
    ap.add_argument("--only")
    a = ap.parse_args()
    for job in a.jobs:
        for d in sorted(p for p in job.iterdir() if (p / "result.json").is_file()):
            task = json.loads((d / "result.json").read_text())["task_name"].split("/")[-1]
            if a.only and a.only != task:
                continue
            tj = d / "agent/mini-swe-agent.trajectory.json"
            if not tj.is_file():
                print(f"{job.name} {task}: no trajectory", flush=True); continue
            traj = json.loads(tj.read_text())
            cmds, cut = commands(traj)
            if cut is None:
                print(f"{job.name} {task}: not refused", flush=True); continue
            out = ROOT / "tmp/traj_replay" / job.name / task
            if (out / "replay.json").is_file():
                print(f"{job.name} {task}: already replayed", flush=True); continue
            shutil.rmtree(out, ignore_errors=True)
            (out / "cmds").mkdir(parents=True); (out / "outs").mkdir()
            for i, (c, _) in enumerate(cmds, 1):
                (out / "cmds" / f"{i:04d}.sh").write_text(c)
            (out / "driver.sh").write_text(DRIVER)
            toml = tomllib.loads((ROOT / "data/deep-swe/tasks" / task / "task.toml").read_text())
            base = re.search(r"git diff --binary ([0-9a-f]{7,40}) HEAD", toml["verifier"]["collect"][0]["command"]).group(1)
            tmo = int(traj["info"]["config"]["environment"].get("timeout") or 30)
            t0 = time.time()
            p = subprocess.run([sys.executable, "-I", str(ROOT / "experiments/DeepSWE/guards/tools/run_in_task.py"), task,
                                "--timeout", "5400", "--out", str(out), "--",
                                f"N={len(cmds)} CUT={cut} TMO={tmo} BASE={base} bash /out/driver.sh"],
                               capture_output=True, text=True, env={**os.environ, "MEM": os.environ.get("MEM", "4g")})
            rcs = {int(l.split()[0]): int(l.split()[1]) for l in (out / "rc.txt").read_text().splitlines()} if (out / "rc.txt").is_file() else {}
            diff_rc = [i for i, (_, r) in enumerate(cmds, 1) if r is not None and i != cut and rcs.get(i) != r]
            graded, pre, fin = norm(d / "artifacts/model.patch"), norm(out / "pre.patch"), norm(out / "final.patch")
            r = {"job": job.name, "task": task, "trial": d.name, "n_cmds": len(cmds), "cut": cut, "timeout": tmo,
                 "driver_ok": "DRIVER_DONE" in p.stdout, "rc": p.returncode, "final_matches_graded": bool(graded) and fin == graded,
                 "pre_equals_final": bool(pre) and pre == fin, "rc_mismatches": diff_rc, "secs": round(time.time() - t0)}
            (out / "replay.json").write_text(json.dumps(r, indent=1))
            print(f"{job.name} {task}: {'faithful' if r['final_matches_graded'] else 'DIVERGED'} pre==final {r['pre_equals_final']} "
                  f"cmds {len(cmds)} cut {cut} rc-mismatch {len(diff_rc)} {r['secs']}s" + ("" if r["driver_ok"] else f" DRIVER FAILED {p.stderr[-200:]}"), flush=True)
    print("REPLAY_TRAJ_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
