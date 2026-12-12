from h import *
require_binary()
variants = [
    ("comma-separated list with auto-reload-config", ["auto-reload-config," + FEATURE], True),
    ("two --enable-feature flags", ["auto-reload-config", FEATURE], True),
]
for name, feats, auto in variants:
    p = Prom("r8", features=feats, cfg=config(31))
    start_or(p)
    pr = p.features_api().get("prometheus", {})
    if pr.get("transactional_reload_config") is not True:
        fail("--enable-feature given as %s: GET /api/v1/features prometheus.transactional_reload_config=%r (expected true)" % (name, pr.get("transactional_reload_config")))
    if pr.get("auto_reload_config") is not True or pr.get("server_mode") is not True or pr.get("agent_mode") is not False:
        fail("--enable-feature given as %s: existing prometheus features changed: auto_reload_config=%r server_mode=%r agent_mode=%r" % (name, pr.get("auto_reload_config"), pr.get("server_mode"), pr.get("agent_mode")))
    code, d, body = p.raw_state()
    if code != 200:
        fail("--enable-feature given as %s: GET /api/v1/status/reload returned HTTP %s (feature not enabled?)" % (name, code))
    p.stop()
done()
