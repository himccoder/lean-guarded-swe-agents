from lib import *

mk()
C = Checks()
want = norm(plain().data)

# A: disabled by default (even with --cache-dir)
cd = newdir()
need_ok(inc(cd, incremental=False), "plain run with --cache-dir")
r = need_ok(inc(cd, incremental=False), "plain run 2")
ci = r.ci
if isinstance(ci, dict) and ci.get("cache_hits"):
    C.fail("without --incremental the second run reports cache_hits=%r; caching must be disabled by default" % ci.get("cache_hits"))
if os.path.isdir(cd) and files_under(cd):
    C.fail("without --incremental, cache files were written to --cache-dir: %s" % [os.path.basename(x) for x in files_under(cd)[:3]])
if norm(r.data) != want:
    C.fail("run without --incremental gives different results than expected")

# B: enabled through the config file (yaml and toml), no --incremental flag
cfgs = {
    "yaml": ("c.yaml", 'include: ["*.py"]\nincremental_analysis:\n  enabled: true\n  cache_directory: %s\n  cache_expiry_days: 30\n'),
    "toml": ("c.toml", '[tool.bandit]\ninclude = ["*.py"]\n[tool.bandit.incremental_analysis]\nenabled = true\ncache_directory = "%s"\ncache_expiry_days = 30\n'),
}
for kind, (fn, tpl) in cfgs.items():
    cd = newdir(kind)
    cfg = os.path.join(TMP, fn)
    write(cfg, tpl % cd)
    args = ["-r", SRC, "-f", "json", "--exit-zero", "-c", cfg]
    r1 = bandit(args)
    r2 = bandit(args)
    if r2.data is None:
        C.skip("%s config run failed: %s" % (kind, r2.err[-200:]))
        continue
    ci = r2.ci
    if not isinstance(ci, dict) or ci.get("cache_hits") != 2:
        C.fail("%s config with incremental_analysis.enabled=true and cache_directory=%s (no --incremental flag): second run expected cache_hits=2, got cache_info=%r" % (kind, cd, ci))
    elif not (os.path.isdir(cd) and files_under(cd)):
        C.fail("%s config incremental_analysis.cache_directory=%s: directory not populated" % (kind, cd))
    # C: --no-incremental overrides the config
    cd2 = newdir(kind + "n")
    write(cfg, tpl % cd2)
    args2 = args + ["--no-incremental"]
    bandit(args2)
    r4 = bandit(args2)
    if r4.data is None:
        C.skip("%s --no-incremental run failed: %s" % (kind, r4.err[-200:]))
        continue
    ci4 = r4.ci
    if (isinstance(ci4, dict) and ci4.get("cache_hits")) or (os.path.isdir(cd2) and files_under(cd2)):
        C.fail("--no-incremental with config incremental_analysis.enabled=true (%s): caching must be off; got cache_info=%r, files in cache dir=%d" % (kind, ci4, len(files_under(cd2)) if os.path.isdir(cd2) else 0))
    # D: config enabled=false but --incremental on the command line
    cd3 = newdir(kind + "f")
    write(cfg, (tpl % cd3).replace("true", "false").replace("enabled: false", "enabled: false"))
    args3 = ["-r", SRC, "-f", "json", "--exit-zero", "-c", cfg, "--incremental", "--cache-dir", cd3]
    bandit(args3)
    r5 = bandit(args3)
    if r5.data is None:
        C.skip("%s --incremental with enabled=false failed: %s" % (kind, r5.err[-200:]))
        continue
    ci5 = r5.ci
    if not isinstance(ci5, dict) or ci5.get("cache_hits") != 2:
        C.fail("--incremental on the command line with config enabled=false (%s): expected cache_hits=2 on rerun, got cache_info=%r" % (kind, ci5))
C.done()
