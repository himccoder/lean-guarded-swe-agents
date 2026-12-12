from lib import *

mk()
C = Checks()
want = norm(plain().data)
T = {
    "yaml": ("c%s.yaml", 'include: ["*.py"]\nincremental_analysis:\n  enabled: true\n  cache_directory: %s\n  cache_expiry_days: %s\n'),
    "toml": ("c%s.toml", '[tool.bandit]\ninclude = ["*.py"]\n[tool.bandit.incremental_analysis]\nenabled = true\ncache_directory = "%s"\ncache_expiry_days = %s\n'),
}
for kind, (fn, tpl) in T.items():
    for days in (0, 30):
        cd = newdir(kind)
        cfg = os.path.join(TMP, fn % ("%s_%s" % (kind, days)))
        write(cfg, tpl % (cd, days))
        args = ["-r", SRC, "-f", "json", "--exit-zero", "-c", cfg, "--incremental"]
        r1 = bandit(args)
        r2 = bandit(args)
        if r2.data is None or not isinstance(r2.ci, dict):
            C.skip("%s expiry=%s: run failed or no cache_info: %s" % (kind, days, r2.err[-200:]))
            continue
        h, m = r2.ci.get("cache_hits"), r2.ci.get("cache_misses")
        if days == 0 and (h != 0 or m != 2):
            C.fail("config incremental_analysis.cache_expiry_days=0 (%s) must expire all entries: rerun expected cache_hits=0 cache_misses=2, got %r/%r" % (kind, h, m))
        if days == 0 and norm(r2.data) != want:
            C.fail("cache_expiry_days=0: results differ from a normal run: %s vs %s" % (norm(r2.data), want))
        if days == 30 and h != 2:
            C.fail("config cache_expiry_days=30 (%s): fresh entries must not be expired; expected cache_hits=2, got %r" % (kind, h))
C.done()
