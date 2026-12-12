#!/bin/bash
# KeyboardInterrupt mid-scan: partial cache saved safely, exception re-raised
exec python -I -c '
import sys, os, json, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
MSG = "cache is corrupted or unreadable"
files = {"m%d.py" % i: "def dead_%d():\n    pass\n" % i for i in range(1, 7)}
root = tmp() / "r13"; write(root, files); cd = tmp() / "r13_cache"
j, err = api(root, cd, patch="interrupt:m4.py")
if not j.get("interrupted"):
    fail("KeyboardInterrupt raised during scavenge() must be re-raised after the partial cache is saved; it was swallowed")
cj, meta, bak = cache_files(cd)
if not cj.is_file() or not meta.is_file():
    fail("after KeyboardInterrupt the partial cache must be saved (cache.json and cache.json.meta); dir has %s" % (sorted(os.listdir(cd)) if cd.exists() else "no dir"))
try:
    data = json.loads(cj.read_text())
except Exception as e:
    fail("partial cache.json saved after KeyboardInterrupt is not valid JSON: %s" % e)
m = json.loads(meta.read_text())
if m.get("sha256") != sha(cj):
    fail("after KeyboardInterrupt cache.json.meta sha256 does not match cache.json")
if not bak.is_file():
    fail("cache.json.bak missing after the interrupted-scan save")
# next run: no corruption warning, correct and complete report
j2, err2 = api(root, cd)
if MSG in err2:
    fail("run after an interrupted scan warns the cache is corrupted: %r" % err2[:200])
exp = sorted(("m%d.py" % i, "dead_%d" % i) for i in range(1, 7))
if names(j2) != exp:
    fail("report after an interrupted run is wrong", "expected %s" % exp, "observed %s" % names(j2))
s, r_ = sets(j2, root, None)
if "m4.py" not in s:
    fail("files not scanned before the interrupt (m4.py) must be scanned on the next run; scanned=%s" % sorted(s))
sys.exit(0)
'
