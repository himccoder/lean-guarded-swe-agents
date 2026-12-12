#!/bin/bash
# SHA-256 in cache.json.meta is verified on load; mismatch is treated as corruption
exec python -I -c '
import sys, os, json, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
ALL = {"a.py", "b.py", "c.py", "d.py"}
MSG = "cache is corrupted or unreadable"
root = tmp() / "r10"; write(root, FLAT); cd = tmp() / "r10_cache"
j, _ = api(root, cd); need_ok(j, "run 1")
cj, meta, bak = cache_files(cd)
if not meta.is_file():
    fail("cache.json.meta was not written, so the checksum cannot be verified")
# control: untouched cache is reused with no warning
j, err = api(root, cd); s, r_ = sets(j, root, ALL)
if MSG in err or s or r_ != ALL:
    fail("untouched cache (checksum matches) should be reused silently", "scanned=%s reused=%s stderr=%r" % (sorted(s), sorted(r_), err[:150]))
# still-valid JSON, but bytes differ from what the checksum covers
data = cj.read_text()
cj.write_text(data + "\n   \n")
j, err = api(root, cd); s, r_ = sets(j, root, ALL)
if MSG not in err:
    fail("cache.json contents no longer match the SHA-256 in cache.json.meta (still valid JSON): expected a warning containing \"%s\" on stderr" % MSG, "observed stderr: %r" % err[:200])
if s != ALL or r_:
    fail("checksum mismatch must trigger a full re-scan", "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
# meta with a wrong checksum
j, err = api(root, cd)   # rewrites a valid cache
cj, meta, bak = cache_files(cd)
meta.write_text(json.dumps({"sha256": "0" * 64}))
j, err = api(root, cd); s, r_ = sets(j, root, ALL)
if MSG not in err or s != ALL or r_:
    fail("cache.json.meta holds a wrong sha256: expected the corruption warning and a full re-scan", "stderr=%r scanned=%s reused=%s" % (err[:150], sorted(s), sorted(r_)))
sys.exit(0)
'
