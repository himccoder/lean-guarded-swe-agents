from lib import *

mk()
FLAGS = [
    (["--incremental"], True), (["--no-incremental"], True), (["--cache-dir"], "D"), (["--cache-size-limit"], "1000000"),
    (["--clear-cache"], False), (["--force-rescan"], False), (["--cache-summary"], False), (["--warm-cache"], False),
    (["--export-cache"], "E"), (["--import-cache"], "I"), (["--list-cached-files"], False), (["--prune-cache"], "30"),
    (["--cache-stats"], False),
]
missing = []
for i, (fl, val) in enumerate(FLAGS):
    a = ["-r", OTHER, "--exit-zero", "-f", "json", "--cache-dir", newdir("f")] if fl[0] != "--cache-dir" else ["-r", OTHER, "--exit-zero", "-f", "json"]
    if fl[0] == "--cache-dir":
        a += ["--cache-dir", newdir("f")]
    elif isinstance(val, str):
        if fl[0] == "--export-cache":
            a += [fl[0], os.path.join(TMP, "e%d.json" % i)]
        elif fl[0] == "--import-cache":
            a += [fl[0], os.path.join(TMP, "does_not_exist.json")]
        else:
            a += [fl[0], val]
    else:
        a += [fl[0]]
    r = bandit(a)
    if unrecognized(r):
        missing.append(fl[0])
if missing:
    fail("bandit rejects these documented options as unrecognized arguments: " + ", ".join(missing))

cache = newdir()
r1 = inc(cache)
if r1.data is None:
    fail("`bandit -r SRC -f json --exit-zero --incremental --cache-dir DIR` gave no JSON output (rc=%s): %s" % (r1.rc, r1.err[-300:]))
r2 = inc(cache)
if r2.data is None:
    fail("second incremental run gave no JSON output (rc=%s): %s" % (r2.rc, r2.err[-300:]))
ci = r2.ci
if not isinstance(ci, dict):
    fail("JSON output of an --incremental run has no cache_info section (keys: %s)" % sorted(r2.data.keys()))
if ci.get("total_files") != 2 or ci.get("cache_hits") != 2 or ci.get("cache_misses") != 0:
    fail("second --incremental run over 2 unchanged files: expected cache_info total_files=2 cache_hits=2 cache_misses=0, got %r" % ({k: ci.get(k) for k in ("total_files", "cache_hits", "cache_misses")},))
print("ok")
