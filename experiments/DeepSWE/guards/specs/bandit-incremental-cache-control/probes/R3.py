from lib import *

mk()
C = Checks()
par = os.path.join(TMP, "parent")
os.makedirs(par)
cache = os.path.join(par, "newcache")
r1 = need_ok(inc(cache), "cold run into a missing cache dir")
if r1.rc != 0:
    C.fail("--incremental --cache-dir %s (directory does not exist yet, parent exists) exited %s" % (cache, r1.rc))
if not os.path.isdir(cache):
    C.fail("--cache-dir %s did not exist and was not created by an --incremental run" % cache)
elif not files_under(cache):
    C.fail("--cache-dir %s was created but nothing was stored in it" % cache)
r2 = need_ok(inc(cache), "rerun")
if (r2.ci or {}).get("cache_hits") != 2:
    C.fail("rerun with the same --cache-dir: expected cache_hits=2, got cache_info=%r" % (r2.ci,))
# a different cache dir is a separate, empty cache
other = newdir("other")
r3 = need_ok(inc(other), "other cache dir")
if (r3.ci or {}).get("cache_hits") != 0:
    C.fail("a different, fresh --cache-dir must start empty: expected cache_hits=0, got %r" % ((r3.ci or {}).get("cache_hits"),))
# --cache-size-limit is accepted and a generous limit does not stop caching
lim = newdir("lim")
need_ok(inc(lim, ["--cache-size-limit", "1000000"]), "--cache-size-limit run")
r5 = need_ok(inc(lim, ["--cache-size-limit", "1000000"]), "--cache-size-limit rerun")
if r5.rc != 0 or (r5.ci or {}).get("cache_hits") != 2:
    C.fail("with --cache-size-limit 1000000 (generous): expected exit 0 and cache_hits=2 on rerun, got rc=%s cache_info=%r" % (r5.rc, r5.ci))
C.done()
