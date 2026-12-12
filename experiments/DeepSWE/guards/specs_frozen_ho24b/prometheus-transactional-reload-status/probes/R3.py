from h import *
require_binary()
p = Prom("r3", cfg=config(31))
start_or(p)
cases = [
    ("unparsable YAML", lambda: write_atomic(p.cfgpath, "global: [unclosed\n  scrape_interval: 9s\n")),
    ("unknown config field", lambda: write_atomic(p.cfgpath, "global:\n  scrape_interval: 9s\nbogus_field_xyz: 1\n")),
    ("missing config file", lambda: os.remove(p.cfgpath)),
]
for name, mk in cases:
    mk()
    code, st, changed = p.attempt("http")
    ctx = "reload with " + name
    if not changed:
        fail("%s: last_reload_id did not change after the failed reload attempt" % ctx)
    if code == 200:
        fail("%s: POST /-/reload returned HTTP 200 (expected an error status)" % ctx)
    probs = check_common(st, ctx)
    if probs:
        fail("%s: " % ctx + "; ".join(probs))
    if not isinstance(st["last_reload_id"], str) or not RFC3339.match(st["last_reload_id"]):
        fail("%s: last_reload_id=%r is not an RFC3339 timestamp" % (ctx, st["last_reload_id"]))
    expect(ctx, st, last_reload_successful=False, error_category="load_error", rollback_attempted=False)
    if st["applied_reloaders"] not in ([], None):
        fail("%s: config load failed but applied_reloaders=%r (expected [])" % (ctx, st["applied_reloaders"]))
    if not isinstance(st["error_message"], str) or not st["error_message"]:
        fail("%s: load_error outcome has empty error_message" % ctx)
    if p.interval_in_config() != 31:
        fail("%s: GET /api/v1/status/config shows scrape_interval %ss; expected the running config (31s) to stay" % (ctx, p.interval_in_config()))
    if p.metric("prometheus_config_last_reload_successful") != 0:
        fail("%s: prometheus_config_last_reload_successful=%r (expected 0)" % (ctx, p.metric("prometheus_config_last_reload_successful")))
# recovery: a later valid config reports a clean success (no stale failure fields)
write_atomic(p.cfgpath, config(33))
code, st, changed = p.attempt("http")
if code != 200 or not changed:
    fail("valid reload after load errors: HTTP %s, outcome updated=%s (expected 200 and a new outcome)" % (code, changed))
expect("valid reload after load errors", st, last_reload_successful=True, error_category="none", rollback_attempted=False)
if not falsy_text(st.get("error_message")) or not falsy_text(st.get("failed_reloader")):
    fail("valid reload after load errors: stale error_message=%r failed_reloader=%r (expected empty)" % (st.get("error_message"), st.get("failed_reloader")))
if p.metric("prometheus_config_last_reload_successful") != 1:
    fail("valid reload after load errors: prometheus_config_last_reload_successful is not 1")
done()
