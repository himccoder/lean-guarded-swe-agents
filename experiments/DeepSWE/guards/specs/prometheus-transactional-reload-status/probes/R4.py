from h import *
require_binary()
rules_bad = os.path.join(TMP, "r4_bad_rules.yml")
write_atomic(rules_bad, BAD_RULES)
p = Prom("r4", cfg=config(31))
start_or(p)


def check_apply_rollback(ctx, code, st, changed, good_interval, bad_interval):
    if not changed:
        fail("%s: last_reload_id did not change after the failed reload attempt" % ctx)
    if code == 200:
        fail("%s: POST /-/reload returned HTTP 200 although a component failed to apply (expected an error status)" % ctx)
    probs = check_common(st, ctx)
    if probs:
        fail("%s: " % ctx + "; ".join(probs))
    expect(ctx, st, last_reload_successful=False, error_category="apply_error", rollback_attempted=True, rollback_successful=True)
    ar = st["applied_reloaders"]
    if not isinstance(ar, list) or not ar:
        fail("%s: apply_error after some components applied, but applied_reloaders=%r (expected the non-empty list of components applied before the failure)" % (ctx, ar))
    if not isinstance(st["failed_reloader"], str) or not st["failed_reloader"] or st["failed_reloader"] in ar:
        fail("%s: failed_reloader=%r must name the component that failed and not be in applied_reloaders=%r" % (ctx, st["failed_reloader"], ar))
    if not isinstance(st["error_message"], str) or not st["error_message"]:
        fail("%s: apply_error outcome has empty error_message" % ctx)
    got = p.interval_in_config()
    if got != good_interval:
        fail("%s: after the failed reload GET /api/v1/status/config shows scrape_interval %ss; the last known-good config (%ss) was not restored (failed config had %ss)" % (ctx, got, good_interval, bad_interval))


# 1. failure in the 4th component (query log file in a missing directory); last known-good = startup config
write_atomic(p.cfgpath, config(44, qlog="/nonexistent_guard_dir/q.log"))
code, st, changed = p.attempt("http")
check_apply_rollback("apply failure (query_log_file in a missing directory) after startup", code, st, changed, 31, 44)
# 2. successful reload, then failure in a late component (invalid rule file); last known-good = the reloaded config
write_atomic(p.cfgpath, config(35))
code, st, changed = p.attempt("http")
if code != 200 or st.get("last_reload_successful") is not True:
    skip("precondition failed: valid reload to scrape_interval 35s gave HTTP %s, outcome %r" % (code, st.get("last_reload_successful")))
write_atomic(p.cfgpath, config(44, rules=[rules_bad]))
code, st, changed = p.attempt("http")
check_apply_rollback("apply failure (invalid rule file) after a successful reload", code, st, changed, 35, 44)
# 3. same failure triggered by SIGHUP
write_atomic(p.cfgpath, config(46, qlog="/nonexistent_guard_dir/q.log"))
code, st, changed = p.attempt("sighup")
check_apply_rollback("apply failure via SIGHUP", None, st, changed, 35, 46)
# 4. server still serves the rolled-back state and recovers on a fixed config
write_atomic(p.cfgpath, config(36))
code, st, changed = p.attempt("http")
if code != 200:
    fail("valid reload after a rolled-back failure returned HTTP %s (expected 200)" % code)
expect("valid reload after rollback", st, last_reload_successful=True, error_category="none", rollback_attempted=False)
if p.interval_in_config() != 36:
    fail("valid reload after rollback: scrape_interval %ss (expected 36s)" % p.interval_in_config())
done()
