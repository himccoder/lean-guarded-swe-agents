from lib import *

mk()
C = Checks()
want = norm(plain().data)
cache = newdir()
populate(cache)
exp = os.path.join(TMP, "export.json")
r = bandit(["-r", SRC, "-f", "json", "--exit-zero", "--incremental", "--cache-dir", cache, "--export-cache", exp])
if unrecognized(r):
    skip("--export-cache not recognized (R0)")
if r.rc != 0:
    C.fail("--export-cache FILE exited %s (with --exit-zero): %s" % (r.rc, r.err[-200:].strip()))
try:
    ex = json.load(open(exp))
except Exception as e:
    C.fail("--export-cache FILE did not write a valid JSON file (%s: %s)" % (type(e).__name__, e))
    C.done()


def find_key(o, key, path=()):
    if isinstance(o, dict):
        if key in o:
            return path + (key,)
        for k, v in o.items():
            p = find_key(v, key, path + (k,))
            if p:
                return p
    return None


kp = find_key(ex, "format_version")
if kp is None:
    C.fail("exported cache file has no format_version key")
    C.done()

# import + merge into a cache that already has other entries
d = newdir()
need_ok(inc(d, target=OTHER), "populate dest with z.py")
r = bandit(["-r", OTHER, "-f", "json", "--incremental", "--cache-dir", d, "--import-cache", exp])
if r.rc != 0:
    C.fail("--import-cache <valid export> exited %s (clean target, no findings): %s" % (r.rc, r.err[-200:].strip()))
r1 = need_ok(inc(d), "src run after import")
if (r1.ci or {}).get("cache_hits") != 2:
    C.fail("after --import-cache of an export of a cache holding a.py and b.py, scanning them expected cache_hits=2, got %r" % ((r1.ci or {}).get("cache_hits"),))
elif norm(r1.data) != want:
    C.fail("results from imported cache differ from a normal run")
r2 = need_ok(inc(d, target=OTHER), "other run after import")
if (r2.ci or {}).get("cache_hits") != 1:
    C.fail("--import-cache must merge: the entry that was already in the destination cache was lost (expected cache_hits=1 for z.py, got %r)" % ((r2.ci or {}).get("cache_hits"),))

# discard cases: exit 0 and nothing imported
bad = {}
bad["not-json"] = "this is not json {{{"
bad["empty-file"] = ""
bad["json-list"] = "[1, 2, 3]"
inc_ex = json.loads(json.dumps(ex))
o = inc_ex
for k in kp[:-1]:
    o = o[k]
o["format_version"] = 99999
bad["incompatible-format_version"] = json.dumps(inc_ex)
for name, text in bad.items():
    f = os.path.join(TMP, "bad_%s.json" % name)
    write(f, text)
    dd = newdir()
    r = bandit(["-r", OTHER, "-f", "json", "--incremental", "--cache-dir", dd, "--import-cache", f])
    if r.rc != 0:
        C.fail("--import-cache with %s input must be discarded gracefully (exit 0), got exit %s: %s" % (name, r.rc, (r.err.strip().splitlines() or [""])[-1]))
        continue
    rr = need_ok(inc(dd), "src run after bad import")
    if (rr.ci or {}).get("cache_hits") != 0:
        C.fail("--import-cache with %s input: nothing must be imported, but a later scan got cache_hits=%r (expected 0)" % (name, (rr.ci or {}).get("cache_hits")))
C.done()
