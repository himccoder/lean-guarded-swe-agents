#!/bin/bash
# missing cache: silent full scan; corrupt/unreadable cache: warning on stderr + full scan
exec python -I -c '
import sys, os, json, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
ALL = {"a.py", "b.py", "c.py", "d.py"}
MSG = "cache is corrupted or unreadable"
root = tmp() / "r9"; write(root, FLAT)
# missing cache (dir does not exist yet): no warning, full scan
cd = tmp() / "r9_missing"
j, err = api(root, cd); need_ok(j, "missing cache"); s, r_ = sets(j, root, ALL)
if s != ALL or r_ or MSG in err or "warn" in err.lower():
    fail("a missing cache must trigger a silent full scan (nothing on stderr)", "scanned=%s reused=%s" % (sorted(s), sorted(r_)), "stderr: %r" % err[:200])
cj, meta, bak = cache_files(cd)
good = cj.read_bytes()
# corruption variants of cache.json (meta left unchanged / removed)
variants = {"garbage bytes": b"\x00\xff not json {{{", "truncated JSON": good[: max(1, len(good) // 2)], "empty file": b"", "invalid UTF-8": b"\xff\xfe\xfa" * 10}
for label, content in variants.items():
    cj.write_bytes(content)
    j, err = api(root, cd); s, r_ = sets(j, root, ALL)
    if MSG not in err:
        fail("cache.json is corrupt (%s): expected a warning containing \"%s\" on stderr" % (label, MSG), "observed stderr: %r" % err[:200])
    if s != ALL or r_:
        fail("cache.json is corrupt (%s): expected a full re-scan" % label, "observed scanned=%s reused=%s" % (sorted(s), sorted(r_)))
    if names(j) != [("a.py","dead_a"),("b.py","dead_b"),("c.py","dead_c"),("d.py","dead_d")]:
        fail("report after recovering from a corrupt cache is wrong: %s" % names(j))
# CLI: corrupt cache gives warning on stderr and the normal report
cdc = tmp() / "r9_cli"
cli(root, ["--cache", "--cache-dir=%s" % cdc, "."])
base = cli(root, ["."])
(cdc / "cache.json").write_text("not json at all")
r = cli(root, ["--cache", "--cache-dir=%s" % cdc, "."])
if MSG not in r.stderr:
    fail("CLI with corrupt cache.json: expected stderr to contain \"%s\"" % MSG, "observed stderr: %r" % r.stderr[:200])
if r.stdout != base.stdout or r.returncode != base.returncode:
    fail("CLI with corrupt cache.json must still print the normal report and exit code", "expected exit %s got %s" % (base.returncode, r.returncode))
# after recovery the cache is valid again (warning-free next run, everything reused)
r = cli(root, ["--cache", "--cache-dir=%s" % cdc, "."])
if MSG in r.stderr:
    fail("after a corrupt cache was rebuilt, the next run still warns: %r" % r.stderr[:200])
sys.exit(0)
'
