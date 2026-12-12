from lib import *

mk()
C = Checks()
cache = newdir()
PAT = re.compile(r"Files cached:\s*(\d+),\s*Files scanned:\s*(\d+)")


def verbose(label, expect):
    r = need_ok(inc(cache, ["-v"]), label)
    m = PAT.search(r.text)
    if not m:
        C.fail("%s: -v --incremental output must show 'Files cached: N, Files scanned: M' (expected '%s'); not found in output" % (label, expect))
    elif (int(m.group(1)), int(m.group(2))) != expect_t[expect]:
        C.fail("%s: expected '%s' but output shows '%s'" % (label, expect, m.group(0)))
    return r


expect_t = {"Files cached: 0, Files scanned: 2": (0, 2), "Files cached: 2, Files scanned: 0": (2, 0), "Files cached: 1, Files scanned: 1": (1, 1)}
r1 = verbose("cold verbose run", "Files cached: 0, Files scanned: 2")
r2 = verbose("verbose rerun", "Files cached: 2, Files scanned: 0")
write(os.path.join(SRC, "b.py"), B_PY_V2)
r3 = verbose("verbose run after modifying b.py", "Files cached: 1, Files scanned: 1")
if not re.search(r"(?i)invalidat|changed|modif|stale|reason|not.cached|expired", r3.text):
    C.fail("verbose output after modifying b.py shows no invalidation reason (expected e.g. 'file_changed' for b.py)")

# metrics in JSON output
cache2 = newdir()
mk()
need_ok(inc(cache2), "metrics cold")
r = need_ok(inc(cache2), "metrics rerun")
met = r.data.get("metrics")


def keys(o, acc):
    if isinstance(o, dict):
        for k, v in o.items():
            acc.setdefault(k, []).append(v)
            keys(v, acc)
    return acc


acc = keys(met, {})
for k in ("cache_hits", "cache_misses"):
    if k not in acc:
        C.fail("JSON `metrics` output must include %s; metrics keys: %s" % (k, sorted(met.keys())[:6] if isinstance(met, dict) else met))
    elif not all(isinstance(v, int) for v in acc[k]):
        C.fail("JSON metrics %s must be an integer, got %r" % (k, acc[k][:3]))
C.done()
