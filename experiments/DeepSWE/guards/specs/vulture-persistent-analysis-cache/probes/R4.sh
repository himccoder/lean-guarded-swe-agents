#!/bin/bash
# incremental: only changed files + transitive importers are re-analyzed (flat import chain a->b->c, d independent)
exec python -I -c '
import sys, os, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
root = tmp() / "r4"; write(root, FLAT); cd = tmp() / "r4_cache"
ALL = {"a.py", "b.py", "c.py", "d.py"}
j1, _ = api(root, cd); need_ok(j1, "run 1")
s, r_ = sets(j1, root, ALL)
if s != ALL or r_:
    fail("first run with an empty cache: expected scanned=all 4 files, reused=none", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
j2, _ = api(root, cd); s, r_ = sets(j2, root, ALL)
if s or r_ != ALL:
    fail("second run with no file changes: expected scanned=none, reused=all 4 files", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
if names(j2) != names(j1):
    fail("second (cached) run reports different unused code than the first run", "first: %s" % names(j1), "second: %s" % names(j2))
bump(root / "c.py", FLAT["c.py"] + "\ndef dead_c2():\n    pass\n")
j3, _ = api(root, cd); s, r_ = sets(j3, root, ALL)
if s != {"c.py", "b.py", "a.py"} or r_ != {"d.py"}:
    fail("after changing c.py (imported by b.py, which is imported by a.py; d.py is unrelated): expected scanned={a.py,b.py,c.py}, reused={d.py}", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
if ("c.py", "dead_c2") not in names(j3):
    fail("after changing c.py the new unused function dead_c2 is not reported")
# changing a leaf importer only re-scans that file
bump(root / "a.py", FLAT["a.py"] + "\ndef dead_a2():\n    pass\n")
j4, _ = api(root, cd); s, r_ = sets(j4, root, ALL)
if s != {"a.py"} or r_ != {"b.py", "c.py", "d.py"}:
    fail("after changing only a.py (nothing imports it): expected scanned={a.py}, reused={b.py,c.py,d.py}", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
sys.exit(0)
'
