from lib import *

mk()
cache = newdir()
base = plain()
want = norm(base.data)
if len(want) < 2:
    skip("fixture has no findings")
C = Checks()

r1 = need_ok(inc(cache), "cold run")
ci = r1.ci
if not isinstance(ci, dict):
    skip("no cache_info (see R0)")
if norm(r1.data) != want:
    C.fail("cold --incremental run reports different results than a normal run: %s vs %s" % (norm(r1.data), want))
if (ci.get("total_files"), ci.get("cache_hits"), ci.get("cache_misses")) != (2, 0, 2):
    C.fail("cold run over 2 files with an empty cache: expected total_files=2 cache_hits=0 cache_misses=2, got %r" % ({k: ci.get(k) for k in ("total_files", "cache_hits", "cache_misses")},))
ic = ci.get("invalidation_counts")
if not isinstance(ic, dict) or any(k not in ic for k in ("file_changed", "config_changed", "expired", "not_cached")):
    C.fail("cache_info.invalidation_counts must have file_changed, config_changed, expired, not_cached; got %r" % (ic,))
elif ic.get("not_cached") != 2:
    C.fail("cold run over 2 files: expected invalidation_counts.not_cached=2, got %r" % (ic,))

# unchanged rerun, WITHOUT --exit-zero: cached results must still be reported and counted for the exit code
r2 = need_ok(inc(cache, exit_zero=False), "rerun")
ci2 = r2.ci or {}
if (ci2.get("cache_hits"), ci2.get("cache_misses")) != (2, 0):
    C.fail("rerun with unchanged files: expected cache_hits=2 cache_misses=0, got %r" % ({k: ci2.get(k) for k in ("total_files", "cache_hits", "cache_misses")},))
if norm(r2.data) != want:
    C.fail("rerun served from cache reports different results: %s vs %s" % (norm(r2.data), want))
if r2.rc != 1:
    C.fail("rerun served from cache over files with findings (no --exit-zero): expected exit 1, got %s" % r2.rc)

# modified file
write(os.path.join(SRC, "b.py"), B_PY_V2)
want2 = norm(plain().data)
r3 = need_ok(inc(cache), "after modification")
ci3 = r3.ci or {}
ic3 = ci3.get("invalidation_counts") or {}
if (ci3.get("cache_hits"), ci3.get("cache_misses")) != (1, 1):
    C.fail("after modifying b.py only: expected cache_hits=1 cache_misses=1, got %r" % ({k: ci3.get(k) for k in ("total_files", "cache_hits", "cache_misses")},))
if norm(r3.data) != want2:
    C.fail("after modifying b.py the results are stale: expected %s got %s" % (want2, norm(r3.data)))
if ic3.get("file_changed") != 1:
    C.fail("after modifying b.py: expected invalidation_counts.file_changed=1, got %r" % (ic3,))

# circular imports
write(os.path.join(SRC, "c1.py"), "import c2\nimport subprocess\nsubprocess.call('ls', shell=True)\n")
write(os.path.join(SRC, "c2.py"), "import c1\nimport c2\n")
cache2 = newdir()
for i in range(2):
    r = inc(cache2)
    if r.rc == 124:
        C.fail("--incremental run on files that import each other (c1 <-> c2, c2 imports itself) did not finish within 150 s (infinite loop?)")
        break
    if r.data is None:
        C.fail("--incremental run on files that import each other (circular imports) failed: rc=%s %s" % (r.rc, r.err[-200:]))
        break
else:
    want3 = norm(plain().data)
    if norm(r.data) != want3 or (r.ci or {}).get("cache_hits") != 4:
        C.fail("circular-import files: second incremental run expected 4 cache hits and normal results, got hits=%r" % ((r.ci or {}).get("cache_hits"),))
C.done()
