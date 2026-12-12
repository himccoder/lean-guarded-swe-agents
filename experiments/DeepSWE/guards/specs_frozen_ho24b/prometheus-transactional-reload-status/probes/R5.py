from h import *
require_binary()
rules_bad = os.path.join(TMP, "r5_bad_rules.yml")
write_atomic(rules_bad, BAD_RULES)
d1 = os.path.join(TMP, "r5_d1"); d2 = os.path.join(TMP, "r5_d2")
os.makedirs(d1); os.makedirs(d2)
p = Prom("r5", cfg=config(31, qlog=d1 + "/q.log"))
start_or(p)
# The startup config writes its query log into d1. Removing d1 makes re-applying the startup config fail
# (query_log_file can no longer be opened), while the new config (query log in d2, invalid rule file) applies its
# query-log component and then fails on the rule files.
shutil.rmtree(d1)
write_atomic(p.cfgpath, config(44, qlog=d2 + "/q.log", rules=[rules_bad]))
code, st, changed = p.attempt("http")
ctx = "failed apply whose rollback also fails"
if not changed:
    fail("%s: last_reload_id did not change after the reload attempt" % ctx)
if code == 200:
    fail("%s: POST /-/reload returned HTTP 200 (expected an error status)" % ctx)
probs = check_common(st, ctx)
if probs:
    fail("%s: " % ctx + "; ".join(probs))
expect(ctx, st, last_reload_successful=False, error_category="rollback_error", rollback_attempted=True, rollback_successful=False)
if not isinstance(st["error_message"], str) or not st["error_message"]:
    fail("%s: rollback_error outcome has empty error_message" % ctx)
if not st["applied_reloaders"] or not isinstance(st["failed_reloader"], str) or not st["failed_reloader"]:
    fail("%s: applied_reloaders=%r failed_reloader=%r (expected a non-empty list and the failed component's name)" % (ctx, st["applied_reloaders"], st["failed_reloader"]))
done()
