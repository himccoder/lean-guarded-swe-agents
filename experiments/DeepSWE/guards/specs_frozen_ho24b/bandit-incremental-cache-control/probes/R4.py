from lib import *

mk()
C = Checks()
cfg = os.path.join(TMP, "prof.yaml")
write(cfg, 'include: ["*.py"]\nprofiles:\n  p1:\n    include: [B602, B404]\n  p2:\n    include: [B602, B404]\n  p3:\n    include: [B301]\n')
CASES = [
    ("-t changed (B602 -> B404)", ["-t", "B602"], ["-t", "B404"]),
    ("-t added", [], ["-t", "B602"]),
    ("-s changed (B404 -> B602)", ["-s", "B404"], ["-s", "B602"]),
    ("-s added", [], ["-s", "B404"]),
    ("-l changed (none -> -ll)", [], ["-ll"]),
    ("-i changed (none -> -iii)", [], ["-iii"]),
    ("profile name changed (same content)", ["-c", cfg, "-p", "p1"], ["-c", cfg, "-p", "p2"]),
]
for label, a, b in CASES:
    cache = newdir()
    ra = inc(cache, a)
    if ra.data is None or unrecognized(ra):
        C.skip("%s: first run failed: %s" % (label, ra.err[-200:]))
        continue
    rb = inc(cache, b)
    if rb.data is None:
        C.skip("%s: second run failed (rc=%s): %s" % (label, rb.rc, rb.err[-200:]))
        continue
    want = norm(plain(b).data)
    ci = rb.ci
    if not isinstance(ci, dict):
        C.skip("%s: no cache_info" % label)
        continue
    if ci.get("cache_hits") != 0:
        C.fail("%s: cache entries made with `%s` were reused for `%s` (cache_hits=%r, expected 0)" % (label, " ".join(a), " ".join(b), ci.get("cache_hits")))
    elif norm(rb.data) != want:
        C.fail("%s: results with `%s` differ from a normal run: got %s expected %s" % (label, " ".join(b), norm(rb.data), want))

# profile content changed under the same name
cache = newdir()
ra = inc(cache, ["-c", cfg, "-p", "p1"])
if ra.data is None:
    C.skip("profile content: first run failed")
else:
    write(cfg, 'include: ["*.py"]\nprofiles:\n  p1:\n    include: [B301]\n  p2:\n    include: [B602, B404]\n  p3:\n    include: [B301]\n')
    rb = inc(cache, ["-c", cfg, "-p", "p1"])
    want = norm(plain(["-c", cfg, "-p", "p1"]).data)
    if rb.data is None or not isinstance(rb.ci, dict):
        C.skip("profile content: second run failed")
    elif rb.ci.get("cache_hits") != 0:
        C.fail("profile p1 changed content (include [B602,B404] -> [B301]) but cached results were reused: cache_hits=%r expected 0" % rb.ci.get("cache_hits"))
    elif norm(rb.data) != want:
        C.fail("after changing profile p1 content the results are stale: got %s expected %s" % (norm(rb.data), want))
C.done()
