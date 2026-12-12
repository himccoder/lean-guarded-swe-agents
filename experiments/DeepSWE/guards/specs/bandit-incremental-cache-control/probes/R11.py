from lib import *

mk()
C = Checks()
want = norm(plain().data)
cache = newdir()
# no --exit-zero on purpose: the tree has findings but warm-cache must exit 0 and report nothing
r = bandit(["-r", SRC, "-f", "json", "--warm-cache", "--cache-dir", cache])
if unrecognized(r):
    skip("--warm-cache not recognized (R0)")
if r.rc != 0:
    C.fail("--warm-cache over files that have findings: expected exit 0, got %s; stderr: %s" % (r.rc, r.err[-200:].strip()))
if isinstance(r.data, dict):
    if r.data.get("results") != []:
        C.fail("--warm-cache must not report issues: expected results [] but got %d results" % len(r.data.get("results") or []))
elif re.search(r"B\d{3}", r.out):
    C.fail("--warm-cache must not report issues, but stdout contains issue ids")
# implies --incremental: the cache is populated afterwards
r2 = need_ok(inc(cache), "run after --warm-cache")
ci = r2.ci or {}
if ci.get("cache_hits") != 2:
    C.fail("after `--warm-cache` (without --incremental) a normal --incremental run over the same files expected cache_hits=2, got %r" % ci.get("cache_hits"))
elif norm(r2.data) != want:
    C.fail("results served from a warmed cache differ from a normal run: %s vs %s" % (norm(r2.data), want))
C.done()
