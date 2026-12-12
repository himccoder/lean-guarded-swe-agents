#!/bin/bash
# runtime signature (cache.__version__, sys.version, vulture package version via importlib.metadata.version) invalidates entries
exec python -I -c '
import sys, os, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
ALL = {"a.py", "b.py", "c.py", "d.py"}
for patch in ("cache_version", "sys_version", "importlib_version"):
    root = tmp() / ("r7_" + patch); write(root, FLAT); cd = tmp() / ("r7c_" + patch)
    j1, _ = api(root, cd); need_ok(j1, "run 1")
    j2, _ = api(root, cd, patch=patch); s, r_ = sets(j2, root, ALL)
    what = {"cache_version": "vulture.cache.__version__", "sys_version": "sys.version", "importlib_version": "importlib.metadata.version(\"vulture\") (called at runtime through the module-level `importlib` import in vulture.cache)"}[patch]
    if s != ALL or r_:
        fail("when %s differs from the one that wrote the cache, all entries must be invalidated (full re-scan)" % what, "expected scanned=all 4 files, reused=none", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
sys.exit(0)
'
