#!/bin/bash
# concurrent vulture processes must not corrupt the cache
exec python -I -c '
import sys, os, json, pathlib, subprocess
sys.path.insert(0, "/guard/probes")
from lib import *
MSG = "cache is corrupted or unreadable"
files = {"m%d.py" % i: "def dead_%d():\n    pass\n" % i for i in range(1, 25)}
root = tmp() / "r14"; write(root, files); cd = tmp() / "r14_cache"
base = cli(root, ["."])
for rnd in range(4):
    if rnd == 2:
        bump(root / "m3.py", "def dead_3():\n    pass\n\ndef extra3():\n    pass\n")
        base = cli(root, ["."])
    ps = [subprocess.Popen([sys.executable, "-m", "vulture", "--cache", "--cache-dir=%s" % cd, "."], cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(5)]
    for p in ps:
        out, err = p.communicate(timeout=240)
        if "unrecognized arguments" in err:
            fail("--cache is not accepted by the CLI")
        if p.returncode != base.returncode or out != base.stdout or "Traceback" in err:
            fail("round %d: concurrent `vulture --cache` process gave wrong result: exit %s (expected %s)" % (rnd, p.returncode, base.returncode), "stdout matches uncached run: %s" % (out == base.stdout), "stderr: %r" % err[-200:])
cj, meta, bak = cache_files(cd)
try:
    json.loads(cj.read_text())
except Exception as e:
    fail("after concurrent runs cache.json is not valid JSON: %s" % e)
if json.loads(meta.read_text()).get("sha256") != sha(cj):
    fail("after concurrent runs cache.json.meta does not match cache.json")
r = cli(root, ["--cache", "--cache-dir=%s" % cd, "."])
if MSG in r.stderr or r.stdout != base.stdout:
    fail("after concurrent runs, a further run reports corruption or a wrong report: %r" % r.stderr[:200])
leftovers = [n for n in os.listdir(cd) if n not in ("cache.json", "cache.json.meta", "cache.json.bak") and not n.endswith((".lock", ".tmp")) and "lock" not in n and "tmp" not in n]
sys.exit(0)
'
