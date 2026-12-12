from lib import *

mk()
C = Checks()
# missing directory: no-op
miss = newdir("missing")
r = bandit(["-r", SRC, "-f", "json", "--exit-zero", "--clear-cache", "--cache-dir", miss])
if unrecognized(r):
    skip("--clear-cache not recognized (R0)")
if r.rc != 0:
    C.fail("--clear-cache --cache-dir %s (directory does not exist) exited %s instead of 0: %s" % (miss, r.rc, r.err[-200:]))
if os.path.exists(miss):
    C.fail("--clear-cache on a missing cache directory must be a no-op, but it created %s" % miss)

# --incremental --clear-cache together: cleared before lookup
cache = newdir()
populate(cache)
r = inc(cache, ["--clear-cache"])
if r.data is not None and isinstance(r.ci, dict) and r.ci.get("cache_hits") != 0:
    C.fail("--incremental --clear-cache: the cache must be cleared before lookup, but cache_hits=%r (expected 0)" % r.ci.get("cache_hits"))
elif r.rc != 0:
    C.fail("--incremental --clear-cache --exit-zero exited %s: %s" % (r.rc, r.err[-200:]))
C.done()
