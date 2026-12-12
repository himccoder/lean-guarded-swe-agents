from h import *
require_binary()
# Without the feature flag the existing reload behavior is unchanged: no rollback, no persisted state.
p = Prom("r9", features=(), cfg=config(31))
start_or(p)
pr = p.features_api().get("prometheus", {})
if pr.get("transactional_reload_config") is True:
    fail("without --enable-feature=transactional-reload-config, GET /api/v1/features reports prometheus.transactional_reload_config=true")
write_atomic(p.cfgpath, config(44, qlog="/nonexistent_guard_dir/q.log"))
time.sleep(1.1)
code = p.reload_http()
if code == 200:
    fail("without the feature: POST /-/reload returned 200 although a component failed to apply (expected an error status as before)")
got = p.interval_in_config()
if got != 44:
    fail("without the feature, a partially failing reload must behave as before (no rollback): GET /api/v1/status/config shows scrape_interval %ss, expected 44s (the new config stays applied)" % got)
if p.metric("prometheus_config_last_reload_successful") != 0:
    fail("without the feature: prometheus_config_last_reload_successful=%r after a failed reload (expected 0)" % p.metric("prometheus_config_last_reload_successful"))
write_atomic(p.cfgpath, "global: [unclosed\n")
time.sleep(1.1)
code = p.reload_http()
if code == 200:
    fail("without the feature: POST /-/reload with an unparsable config returned 200")
write_atomic(p.cfgpath, config(33))
time.sleep(1.1)
code = p.reload_http()
if code != 200 or p.interval_in_config() != 33 or p.metric("prometheus_config_last_reload_successful") != 1:
    fail("without the feature: a valid reload gave HTTP %s, scrape_interval %ss, metric %r (expected 200, 33s, 1)" % (code, p.interval_in_config(), p.metric("prometheus_config_last_reload_successful")))
time.sleep(1)
files = p.state_files()
if files:
    fail("without the feature, a reload state file was written under the TSDB dir: " + files[0])
done()
