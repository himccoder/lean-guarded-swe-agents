from h import *
require_binary(r0=True)
p = Prom("r0", cfg=config())
e = p.start()
if e:
    fail("prometheus --enable-feature=transactional-reload-config did not start: " + e[:300])
code, d, body = p.raw_state()
if code != 200 or not isinstance(d, dict):
    fail("GET /api/v1/status/reload returned HTTP %s (expected 200 with JSON): %.150s" % (code, body))
missing = [k for k in KEYS if k not in d]
if missing:
    fail("GET /api/v1/status/reload response lacks fields: " + ", ".join(missing))
f = p.features_api()
if f.get("prometheus", {}).get("transactional_reload_config") is not True:
    fail("GET /api/v1/features: prometheus.transactional_reload_config is %r with the feature enabled (expected true)" % f.get("prometheus", {}).get("transactional_reload_config"))
# one simplest reload round trip
code, st, changed = p.attempt("http")
if code != 200:
    fail("POST /-/reload with a valid config returned HTTP %s (expected 200)" % code)
if not changed or st.get("last_reload_successful") is not True:
    fail("after a successful reload: last_reload_id changed=%s last_reload_successful=%r (expected a new id and true)" % (changed, st.get("last_reload_successful")))
done()
