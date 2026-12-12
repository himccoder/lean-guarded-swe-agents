from h import *
require_binary()


def check_success(ctx, code, st, changed, prev_id, interval, p):
    if code is not None and code != 200:
        fail("%s: reload with a valid config returned HTTP %s (expected 200)" % (ctx, code))
    if not changed:
        fail("%s: last_reload_id did not change after a reload attempt (still %r)" % (ctx, st.get("last_reload_id")))
    probs = check_common(st, ctx)
    if probs:
        fail("%s: " % ctx + "; ".join(probs))
    if not isinstance(st["last_reload_id"], str) or not RFC3339.match(st["last_reload_id"]):
        fail("%s: last_reload_id=%r is not an RFC3339 timestamp" % (ctx, st["last_reload_id"]))
    expect(ctx, st, last_reload_successful=True, error_category="none", rollback_attempted=False)
    if not falsy_text(st["error_message"]):
        fail("%s: successful reload but error_message=%r (expected empty)" % (ctx, st["error_message"]))
    if not falsy_text(st["failed_reloader"]):
        fail("%s: successful reload but failed_reloader=%r (expected empty)" % (ctx, st["failed_reloader"]))
    ar = st["applied_reloaders"]
    if not ar or not all(isinstance(x, str) and x for x in ar):
        fail("%s: successful reload but applied_reloaders=%r (expected a non-empty list of reloader names)" % (ctx, ar))
    tm = st["reloader_timings_ms"]
    if not isinstance(tm, dict) or not tm or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in tm.values()):
        fail("%s: successful reload but reloader_timings_ms=%r (expected a non-empty object of numbers)" % (ctx, tm))
    got = p.interval_in_config()
    if got != interval:
        fail("%s: after a successful reload GET /api/v1/status/config shows scrape_interval %ss (expected %ss)" % (ctx, got, interval))


# table of triggers: HTTP POST /-/reload, SIGHUP
p = Prom("r2", cfg=config(31))
start_or(p)
for i, how in enumerate(("http", "sighup", "http")):
    iv = 40 + i
    write_atomic(p.cfgpath, config(iv))
    prev = p.state().get("last_reload_id")
    code, st, changed = p.attempt(how)
    check_success("reload via " + how, code, st, changed, prev, iv, p)
p.stop()

# trigger: automatic reload on config change (auto-reload-config together with transactional-reload-config)
q = Prom("r2auto", features=(FEATURE, "auto-reload-config"), extra=("--config.auto-reload-interval=1s",), cfg=config(31))
start_or(q)
write_atomic(q.cfgpath, config(47))
st, changed = q.wait_new(q.state().get("last_reload_id"), 45)
if not changed:
    fail("with --enable-feature=transactional-reload-config,auto-reload-config, an automatic reload of a changed valid config did not update GET /api/v1/status/reload within 45s")
if st.get("last_reload_successful") is not True or st.get("error_category") != "none":
    fail("automatic reload of a valid config: last_reload_successful=%r error_category=%r (expected true, \"none\")" % (st.get("last_reload_successful"), st.get("error_category")))
done()
