#!/bin/bash
# --cache-clear removes all contents of the cache dir before running
exec python -I -c '
import sys, os, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
root = tmp() / "r2"; write(root, FLAT)
base = cli(root, ["."])
for extra in ([], ["--cache"]):
    cd = tmp() / ("r2_cache" + ("_c" if extra else ""))
    write(cd, {"stray.txt": "x", "sub/inner.txt": "y", "cache.json": "{}"})
    r = cli(root, ["--cache-clear", "--cache-dir=%s" % cd, *extra, "."])
    if "unrecognized arguments" in r.stderr:
        fail("--cache-clear is not accepted by the CLI: " + r.stderr.strip().splitlines()[-1])
    if r.returncode != base.returncode or r.stdout != base.stdout:
        fail("`vulture --cache-clear --cache-dir=DIR %s .` changed the report/exit code" % " ".join(extra), "expected exit %s, got %s" % (base.returncode, r.returncode), "stderr: %r" % r.stderr[:200])
    left = [p.name for p in cd.rglob("*") if p.name in ("stray.txt", "inner.txt")] if cd.exists() else []
    if left or (cd / "sub").exists():
        fail("--cache-clear must remove all contents of the cache dir before running, but these remain: %s" % left or ["sub/"])
    if extra and not (cd / "cache.json").is_file():
        fail("with --cache --cache-clear the cache should be rebuilt: DIR/cache.json missing after the run")
# clearing a cache dir that does not exist must not fail
r = cli(root, ["--cache-clear", "--cache-dir=%s" % (tmp() / "r2_nonexistent"), "."])
if r.returncode != base.returncode or "Traceback" in r.stderr:
    fail("--cache-clear with a non-existent cache dir should not fail; exit %s, stderr %r" % (r.returncode, r.stderr[-200:]))
sys.exit(0)
'
