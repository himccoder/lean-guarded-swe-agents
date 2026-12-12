#!/bin/bash
# --cache / --cache-dir CLI: same report as without cache, cache.json written with "modules"; default dir .vulture-cache/
exec python -I -c '
import sys, json, pathlib, os
sys.path.insert(0, "/guard/probes")
from lib import *
root = tmp() / "r1"; write(root, FLAT)
base = cli(root, ["."])
cd = tmp() / "r1_cache"
r = cli(root, ["--cache", "--cache-dir=%s" % cd, "."])
if "unrecognized arguments" in r.stderr or "--cache" in r.stderr and r.returncode == 2:
    fail("vulture --cache --cache-dir=DIR . is rejected: " + r.stderr.strip().splitlines()[-1])
if r.returncode != base.returncode or r.stdout != base.stdout:
    fail("`vulture --cache --cache-dir=DIR .` must give the same report/exit code as without --cache.",
         "expected exit %s, got %s" % (base.returncode, r.returncode),
         "expected stdout: %r" % base.stdout[:200], "observed stdout: %r" % r.stdout[:200])
cj = cd / "cache.json"
if not cj.is_file():
    fail("after `vulture --cache --cache-dir=DIR .`, DIR/cache.json was not written (dir listing: %s)" % (sorted(os.listdir(cd)) if cd.exists() else "no dir"))
try:
    data = json.loads(cj.read_text())
except Exception as e:
    fail("cache.json is not valid JSON: %s" % e)
mods = data.get("modules") if isinstance(data, dict) else None
if not isinstance(mods, dict) or not mods:
    fail("cache.json must be a JSON object with a non-empty \"modules\" mapping; got top-level keys %s" % (list(data) if isinstance(data, dict) else type(data).__name__))
missing = [n for n in ("a.py", "b.py", "c.py", "d.py") if not any(k.replace("\\", "/").endswith("/" + n) or k == n for k in mods)]
if missing:
    fail("\"modules\" has no entry for scanned files %s; keys: %s" % (missing, list(mods)[:6]))
# default cache dir
root2 = tmp() / "r1_default"; write(root2, FLAT)
r2 = cli(root2, ["--cache", "."])
if r2.returncode != base.returncode or r2.stdout != base.stdout:
    fail("`vulture --cache .` (default cache dir) changed the report: exit %s, stdout %r" % (r2.returncode, r2.stdout[:200]))
if not (root2 / ".vulture-cache" / "cache.json").is_file():
    fail("`vulture --cache .` should write .vulture-cache/cache.json in the working directory by default")
sys.exit(0)
'
