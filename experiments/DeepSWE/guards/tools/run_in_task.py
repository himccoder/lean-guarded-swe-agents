"""Run a bash command in a fresh container of a task's agent image (the unmodified starting repo at /app).

The container has no network, 2 CPUs and MEM (default 3g) of memory, and is removed afterwards. The task's spec
directory (experiments/DeepSWE/guards/specs/<task>) is mounted read-only at /guard, and a writable scratch
directory (tmp/guard_out/<task>) at /out. Only SLOTS (default 2) of these containers run at once on this
machine, so they don't starve the agent runs sharing Docker; a caller waits for a free slot.

Usage:
  .venv-pier/bin/python -I experiments/DeepSWE/guards/tools/run_in_task.py <task> [--timeout 900] -- '<bash command>'
Exit status: the command's exit status, or 124 on timeout.
"""

import argparse
import fcntl
import os
import pathlib
import subprocess
import sys
import time
import tomllib
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[4]
LOCKDIR = ROOT / "tmp" / "guard_locks"


def image_of(task: str) -> str:
    toml = ROOT / "data" / "deep-swe" / "tasks" / task / "task.toml"
    return tomllib.loads(toml.read_text())["environment"]["docker_image"]


def acquire_slot(slots: int):
    LOCKDIR.mkdir(parents=True, exist_ok=True)
    waited = False
    while True:
        for i in range(slots):
            f = open(LOCKDIR / f"slot{i}.lock", "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except BlockingIOError:
                f.close()
        if not waited:
            print("[run_in_task] waiting for a free container slot ...", file=sys.stderr, flush=True)
            waited = True
        time.sleep(5)


def main() -> int:
    ap = argparse.ArgumentParser(usage="run_in_task.py <task> [--timeout S] -- '<bash command>'")
    ap.add_argument("task")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--out", type=pathlib.Path, default=None,
                    help="host dir mounted at /out (default tmp/guard_out/<task>); replays use one per label")
    argv = sys.argv[1:]
    if "--" not in argv:
        ap.error("put the command after --")
    k = argv.index("--")
    a = ap.parse_args(argv[:k])
    cmd = argv[k + 1:]
    if not cmd:
        ap.error("no command given")
    spec = (pathlib.Path(os.environ.get("GUARD_SPECS_ROOT") or ROOT / "experiments/DeepSWE/guards/specs")).resolve() / a.task
    out = a.out.resolve() if a.out else ROOT / "tmp" / "guard_out" / a.task
    spec.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    img = image_of(a.task)
    if subprocess.run(["docker", "image", "inspect", img], capture_output=True).returncode != 0:
        subprocess.run(["docker", "pull", "-q", "--platform", "linux/amd64", img], check=True, stdout=sys.stderr)
    lock = acquire_slot(int(os.environ.get("SLOTS", "3")))
    name = f"guard-{a.task[:40]}-{uuid.uuid4().hex[:6]}"
    argv = ["docker", "run", "--rm", "--name", name, "--network", "none", "--platform", "linux/amd64",
            "--cpus", "2", "--memory", os.environ.get("MEM", "3g"),
            "-v", f"{spec}:/guard:ro", "-v", f"{out}:/out", "-w", "/app", img, "bash", "-c", " ".join(cmd)]
    try:
        return subprocess.run(argv, timeout=a.timeout).returncode
    except subprocess.TimeoutExpired:
        print(f"[run_in_task] TIMEOUT after {a.timeout}s; removing {name}", file=sys.stderr)
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        return 124
    finally:
        lock.close()


if __name__ == "__main__":
    sys.exit(main())
