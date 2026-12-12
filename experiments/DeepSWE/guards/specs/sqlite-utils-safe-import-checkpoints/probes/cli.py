from lib import *
import subprocess, json
def run(*args, stdin=None):
    p = subprocess.run(["python", "-m", "sqlite_utils"] + [str(a) for a in args], input=stdin,
                       capture_output=True, text=True, cwd="/app", timeout=120)
    return p.returncode, p.stdout + p.stderr
