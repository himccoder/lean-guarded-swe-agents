#!/bin/bash
# preserve: without cache options nothing changes and no cache is created
exec python -I -c '
import sys, os, json, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
import subprocess
root = tmp() / "r15"; write(root, FLAT)
r = cli(root, ["."])
exp = "a.py:6: unused function \x27dead_a\x27 (60% confidence)\nb.py:6: unused function \x27dead_b\x27 (60% confidence)\nc.py:4: unused function \x27dead_c\x27 (60% confidence)\nd.py:1: unused function \x27dead_d\x27 (60% confidence)\n"
if r.returncode != 3 or r.stdout != exp:
    fail("plain `vulture .` output changed", "expected exit 3 and %r" % exp[:120], "observed exit %s and %r" % (r.returncode, r.stdout[:200]))
if (root / ".vulture-cache").exists():
    fail("running vulture without --cache must not create .vulture-cache/")
r = cli(root, ["--min-confidence", "100", "--sort-by-size", "."])
if r.returncode != 0 or r.stdout:
    fail("`vulture --min-confidence 100 --sort-by-size .` should report nothing (exit 0); observed exit %s %r" % (r.returncode, r.stdout[:100]))
# API without cache args still works
code = "from vulture import Vulture\nv = Vulture()\nv.scavenge([\x27.\x27])\nprint(sorted(i.name for i in v.get_unused_code()))\n"
r = subprocess.run([sys.executable, "-c", code], cwd=str(root), capture_output=True, text=True)
if r.returncode != 0 or r.stdout.strip() != "[\x27dead_a\x27, \x27dead_b\x27, \x27dead_c\x27, \x27dead_d\x27]":
    fail("Vulture() without cache arguments must keep working; observed exit %s stdout %r stderr %r" % (r.returncode, r.stdout[:100], r.stderr[-150:]))
if (root / ".vulture-cache").exists() or list(root.glob("**/cache.json")):
    fail("Vulture() without cache_dir must not write any cache files")
sys.exit(0)
'
