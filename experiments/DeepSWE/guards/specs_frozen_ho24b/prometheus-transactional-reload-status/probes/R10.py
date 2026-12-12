from h import *
require_binary()
rules_bad = os.path.join(TMP, "r10_bad_rules.yml")
write_atomic(rules_bad, BAD_RULES)
p = Prom("r10", cfg=config(31))
start_or(p)
order = ["db_storage", "remote_storage", "web_handler", "query_engine", "scrape", "scrape_sd", "notify", "notify_sd", "rules", "tracing"]
for name, cfg, failing in [
    ("query_log_file in a missing directory", config(44, qlog="/nonexistent_guard_dir/q.log"), "query_engine"),
    ("invalid rule file", config(45, rules=[rules_bad]), "rules"),
]:
    write_atomic(p.cfgpath, cfg)
    code, st, changed = p.attempt("http")
    if not changed or st.get("error_category") != "apply_error":
        skip("precondition failed for %s: changed=%s category=%r" % (name, changed, st.get("error_category")))
    want = order[:order.index(failing)]
    if st.get("failed_reloader") != failing or st.get("applied_reloaders") != want:
        fail("%s: failed_reloader=%r applied_reloaders=%r; expected the existing reloader names in execution order, stopping at the first failure: %r and %r" % (name, st.get("failed_reloader"), st.get("applied_reloaders"), failing, want))
done()
