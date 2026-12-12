#!/bin/bash
# cache_settings changes trigger a full re-scan; unchanged settings reuse
exec python -I -c '
import sys, os, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
ALL = {"a.py", "b.py", "c.py", "d.py"}
root = tmp() / "r8"; write(root, FLAT); cd = tmp() / "r8_cache"
S1 = {"min_confidence": 60, "ignore_names": ["foo*"]}
j1, _ = api(root, cd, settings=S1); need_ok(j1, "run 1")
j2, _ = api(root, cd, settings=S1); s, r_ = sets(j2, root, ALL)
if s or r_ != ALL:
    fail("same cache_settings and no file changes: expected scanned=none, reused=all", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
j3, _ = api(root, cd, settings={"min_confidence": 80, "ignore_names": ["foo*"]}); s, r_ = sets(j3, root, ALL)
if s != ALL or r_:
    fail("changing cache_settings must trigger a full re-scan", "expected scanned=all 4 files, reused=none", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
j4, _ = api(root, cd, settings={"min_confidence": 80, "ignore_names": ["foo*", "bar"]}); s, r_ = sets(j4, root, ALL)
if s != ALL or r_:
    fail("changing a nested value in cache_settings must trigger a full re-scan", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
sys.exit(0)
'
