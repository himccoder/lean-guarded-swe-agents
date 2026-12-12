#!/bin/bash
# deleted / renamed files are cleaned from the cache
exec python -I -c '
import sys, os, json, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
root = tmp() / "r12"; write(root, FLAT); cd = tmp() / "r12_cache"
j1, _ = api(root, cd); need_ok(j1, "run 1")
cj, meta, bak = cache_files(cd)
norm_d = j1["norm"][str(root / "d.py")]
if norm_d not in json.loads(cj.read_text()).get("modules", {}):
    fail("cache.json \"modules\" has no entry for d.py (normalized path %s) after the first run" % norm_d)
os.remove(root / "d.py")
j2, _ = api(root, cd)
mods = json.loads(cj.read_text()).get("modules", {})
if norm_d in mods:
    fail("d.py was deleted but is still in cache.json \"modules\"")
if any(norm_d == p for p in j2.get("scanned", []) + j2.get("reused", [])):
    fail("deleted file d.py still appears in _cache_stats scanned/reused")
if any(i[0].endswith("d.py") for i in j2["items"]):
    fail("deleted file d.py still reported as containing unused code: %s" % names(j2))
s, r_ = sets(j2, root, None)
if s or r_ != {"a.py", "b.py", "c.py"}:
    fail("after deleting d.py (nobody imports it): expected scanned=none, reused={a.py,b.py,c.py}", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
# rename
norm_c = j1["norm"][str(root / "c.py")]
os.rename(root / "c.py", root / "c_renamed.py")
j3, _ = api(root, cd)
mods = json.loads(cj.read_text()).get("modules", {})
if norm_c in mods:
    fail("c.py was renamed to c_renamed.py but the old path is still in cache.json \"modules\"")
if not any(k.endswith("c_renamed.py") for k in mods):
    fail("renamed file c_renamed.py has no entry in cache.json \"modules\" after the run")
if any(i[0].endswith("/c.py") or i[0] == "c.py" for i in j3["items"]):
    fail("old path c.py still reported after rename: %s" % names(j3))
sys.exit(0)
'
