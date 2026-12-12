#!/bin/bash
# incremental with package layout: relative imports, absolute package imports, nested package
exec python -I -c '
import sys, os, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
root = tmp() / "r5"; write(root, PKG); cd = tmp() / "r5_cache"
j1, _ = api(root, cd); need_ok(j1, "run 1")
bump(root / "pkg/y.py", PKG["pkg/y.py"] + "\ndef dead_y2():\n    pass\n")
j2, _ = api(root, cd); s, r_ = sets(j2, root, None)
must_scan = {"pkg/y.py", "pkg/x.py", "pkg/z.py", "pkg/sub/w.py"}
if not must_scan <= s:
    fail("after changing pkg/y.py, every file that imports it (pkg/x.py via `from . import y`, pkg/z.py via `from pkg.y import fy`, pkg/sub/w.py via `from ..y import fy`) must be re-analyzed", "missing from scanned: %s" % sorted(must_scan - s), "scanned=%s" % sorted(s))
if "other.py" in s or "other.py" not in r_:
    fail("other.py does not import pkg/y.py and must be reused from the cache, not re-scanned", "scanned=%s reused=%s" % (sorted(s), sorted(r_)))
if ("y.py", "dead_y2") not in names(j2):
    fail("new unused function dead_y2 in pkg/y.py is not reported after the change")
sys.exit(0)
'
