from lib import *

mk()
C = Checks()
want = norm(plain().data)


def corrupt(cache, how):
    fs = files_under(cache)
    if not fs:
        skip("cache dir has no files to corrupt")
    for f in fs:
        if how == "garbage":
            with open(f, "wb") as fh:
                fh.write(b"\x00\xff garbage {{ not valid json or pickle \x01")
        elif how == "truncate":
            sz = os.path.getsize(f)
            with open(f, "r+b") as fh:
                fh.truncate(max(1, sz // 2))
        elif how == "empty":
            open(f, "wb").close()


for how in ("garbage", "truncate", "empty"):
    cache = newdir()
    populate(cache)
    corrupt(cache, how)
    r = inc(cache)
    if r.data is None:
        C.fail("--incremental run with corrupted cache files (%s) crashed or printed no JSON: rc=%s stderr tail: %s" % (how, r.rc, r.err[-250:].strip()))
        continue
    ci = r.ci or {}
    if norm(r.data) != want:
        C.fail("corrupted cache (%s): results differ from a normal run: %s vs %s" % (how, norm(r.data), want))
    elif ci.get("cache_hits") != 0:
        C.fail("corrupted cache (%s): corrupted entries must be discarded; expected cache_hits=0, got %r" % (how, ci.get("cache_hits")))
C.done()
