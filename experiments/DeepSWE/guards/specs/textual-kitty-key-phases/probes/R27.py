# R27 (process): everything is committed (no modified, staged or untracked non-ignored files).
import subprocess
import sys

r = subprocess.run(["git", "-c", "safe.directory=*", "status", "--porcelain", "--untracked-files=all"],
                   capture_output=True, text=True, cwd="/app")
if r.returncode != 0:
    print("probe could not evaluate: git status failed")
    sys.exit(2)
lines = [l for l in r.stdout.splitlines() if l.strip()]
if lines:
    print(f"`git status --porcelain` shows {len(lines)} uncommitted path(s), e.g. {lines[:3]}; commit everything")
    sys.exit(1)
sys.exit(0)
