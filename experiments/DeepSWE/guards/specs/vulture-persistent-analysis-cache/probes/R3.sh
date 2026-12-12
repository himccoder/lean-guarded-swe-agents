#!/bin/bash
# get_cache_path, normalize_path, "modules" keys, and files written on the FIRST save (bak + meta)
exec python -I -c '
import sys, os, json, pathlib
sys.path.insert(0, "/guard/probes"); sys.path.insert(1, os.getcwd())
from lib import *
try:
    import vulture.cache as c
except ImportError as e:
    fail("module vulture.cache cannot be imported: %s" % e)
for n in ("normalize_path", "get_cache_path"):
    if not hasattr(c, n):
        fail("vulture.cache.%s is missing" % n)
if not hasattr(c, "__version__"):
    fail("vulture.cache.__version__ is missing")
cd = tmp() / "r3_cache"
gp = c.get_cache_path(cd)
if not isinstance(gp, pathlib.Path) or gp != pathlib.Path(cd) / "cache.json":
    fail("vulture.cache.get_cache_path(cache_dir) should return pathlib.Path(cache_dir)/\"cache.json\"; got %r" % (gp,))
root = tmp() / "r3"; write(root, FLAT)
js, err = api(root, cd)
cj, meta, bak = cache_files(cd)
if not cj.is_file():
    fail("cache.json not written after the first scan with cache_dir")
if not bak.is_file():
    fail("cache.json.bak must be written on every successful save, even the very first one; dir has %s" % sorted(os.listdir(cd)))
if not meta.is_file():
    fail("cache.json.meta must be written on every successful save, even the very first one; dir has %s" % sorted(os.listdir(cd)))
try:
    m = json.loads(meta.read_text())
except Exception as e:
    fail("cache.json.meta is not valid JSON: %s" % e)
if not isinstance(m, dict) or m.get("sha256") != sha(cj):
    fail("cache.json.meta must be a JSON object whose \"sha256\" is the SHA-256 hex digest of cache.json", "expected %s" % sha(cj), "observed %r" % (m.get("sha256") if isinstance(m, dict) else m))
try:
    json.loads(bak.read_text())
except Exception:
    fail("cache.json.bak should be a copy (backup) of the cache, but is not valid JSON")
data = json.loads(cj.read_text())
mods = data.get("modules")
if not isinstance(mods, dict):
    fail("cache.json top level must contain a \"modules\" mapping")
expected = set(js["norm"].values())
if not expected <= set(mods):
    fail("\"modules\" keys must be vulture.cache.normalize_path(path) of every scanned file", "missing keys: %s" % sorted(expected - set(mods))[:3], "present: %s" % sorted(mods)[:3])
sys.exit(0)
'
