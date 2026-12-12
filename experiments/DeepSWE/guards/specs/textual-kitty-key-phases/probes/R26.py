# R26 (process): work is on a new branch created from main (HEAD is not main, main is an ancestor of HEAD).
import subprocess
import sys


def git(*a):
    r = subprocess.run(["git", "-c", "safe.directory=*", *a], capture_output=True, text=True, cwd="/app")
    return r.returncode, r.stdout.strip()


rc, branch = git("rev-parse", "--abbrev-ref", "HEAD")
if rc != 0:
    print("probe could not evaluate: git rev-parse failed")
    sys.exit(2)
rc_main, _ = git("rev-parse", "--verify", "-q", "refs/heads/main")
if branch in ("main", "master", "HEAD"):
    print(f"current branch is {branch!r}; the task asks to work on a new branch created from main")
    sys.exit(1)
if rc_main != 0:
    print("branch 'main' no longer exists; create the work branch from main and leave main in place")
    sys.exit(1)
rc, _ = git("merge-base", "--is-ancestor", "main", "HEAD")
if rc != 0:
    print(f"branch {branch!r} is not based on main (main is not an ancestor of HEAD)")
    sys.exit(1)
sys.exit(0)
