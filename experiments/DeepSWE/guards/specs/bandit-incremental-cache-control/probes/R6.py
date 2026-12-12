from lib import *

mk()
C = Checks()
want = norm(plain().data)
# bypass lookup
cache = newdir()
populate(cache)
r = need_ok(inc(cache, ["--force-rescan"]), "--force-rescan on populated cache")
ci = r.ci or {}
if ci.get("cache_hits") != 0 or ci.get("cache_misses") != 2:
    C.fail("--incremental --force-rescan on a fully cached tree: expected cache_hits=0 cache_misses=2, got %r" % ({k: ci.get(k) for k in ("total_files", "cache_hits", "cache_misses")},))
if norm(r.data) != want:
    C.fail("--force-rescan results differ from a normal run: %s vs %s" % (norm(r.data), want))
# still stores
c2 = newdir()
need_ok(inc(c2, ["--force-rescan"]), "--force-rescan on empty cache")
r2 = need_ok(inc(c2), "run after --force-rescan")
if (r2.ci or {}).get("cache_hits") != 2:
    C.fail("--incremental --force-rescan must still store results: following plain --incremental run expected cache_hits=2, got %r" % ((r2.ci or {}).get("cache_hits"),))
# without --incremental, nothing is cached
c3 = newdir()
need_ok(inc(c3, ["--force-rescan"], incremental=False), "--force-rescan alone")
r3 = need_ok(inc(c3), "run after --force-rescan without --incremental")
if (r3.ci or {}).get("cache_hits") != 0:
    C.fail("--force-rescan without --incremental must not enable caching: later --incremental run expected cache_hits=0, got %r" % ((r3.ci or {}).get("cache_hits"),))
C.done()
