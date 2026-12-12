from lib import *

mk()
C = Checks()
cache = newdir()
populate(cache)
base = ["-r", SRC, "--exit-zero", "--incremental", "--cache-dir", cache]

r = bandit(base + ["--cache-summary"])
m = re.search(r"Cached files:\s*(\d+)", r.text)
if not m:
    C.fail("--cache-summary on a cache holding 2 files must print 'Cached files: 2'; output was: %s" % r.text.strip()[-200:])
elif int(m.group(1)) != 2:
    C.fail("--cache-summary on a cache holding 2 files: expected 'Cached files: 2', got '%s'" % m.group(0))

r = bandit(base + ["--cache-stats"])
m = re.search(r"cache_file_size_bytes\W+(\d+)", r.text)
if "cache_file_size_bytes" not in r.text:
    C.fail("--cache-stats output must include cache_file_size_bytes; output was: %s" % r.text.strip()[-200:])
elif m and int(m.group(1)) <= 0:
    C.fail("--cache-stats on a populated cache reports cache_file_size_bytes=%s, expected > 0" % m.group(1))

r = bandit(base + ["--list-cached-files"])
lines = [l.strip() for l in r.out.splitlines() if l.strip()]
hit = {n: [l for l in lines if l.endswith(n)] for n in ("a.py", "b.py")}
if r.rc != 0:
    C.fail("--list-cached-files exited %s (with --exit-zero)" % r.rc)
elif any(len(v) != 1 for v in hit.values()):
    C.fail("--list-cached-files must print one cached path per line; expected exactly one line ending in a.py and one in b.py, got stdout lines: %s" % lines[:6])
elif any(("a.py" in l and "b.py" in l) for l in lines):
    C.fail("--list-cached-files printed two paths on one line: %s" % lines[:4])

r = bandit(base + ["--prune-cache", "3650"])
if r.rc != 0:
    C.fail("--prune-cache 3650 exited %s instead of 0: %s" % (r.rc, r.err[-200:]))
r = bandit(base + ["--list-cached-files"])
lines = [l.strip() for l in r.out.splitlines() if l.strip()]
if not (any(l.endswith("a.py") for l in lines) and any(l.endswith("b.py") for l in lines)):
    C.fail("--prune-cache 3650 removed entries that are only seconds old; --list-cached-files afterwards printed: %s" % lines[:6])
C.done()
