from h import *
require_binary()
p = Prom("r1", cfg=config())
start_or(p)
for phase in ("after startup", "after restart"):
    st = p.state()
    probs = check_common(st, phase)
    if probs:
        fail("GET /api/v1/status/reload " + phase + ": " + "; ".join(probs))
    bad = []
    if st["last_reload_id"] != "":
        bad.append("last_reload_id=%r (expected \"\")" % st["last_reload_id"])
    if st["last_reload_successful"] is not False:
        bad.append("last_reload_successful=%r (expected false)" % st["last_reload_successful"])
    if st["error_category"] != "none":
        bad.append("error_category=%r (expected \"none\")" % st["error_category"])
    if st["applied_reloaders"] != []:
        bad.append("applied_reloaders=%r (expected [])" % (st["applied_reloaders"],))
    if st["reloader_timings_ms"] != {}:
        bad.append("reloader_timings_ms=%r (expected {})" % (st["reloader_timings_ms"],))
    if bad:
        fail("Before any reload attempt (" + phase + "), GET /api/v1/status/reload has " + "; ".join(bad))
    time.sleep(2)
    files = p.state_files()
    if files:
        fail("Before any reload attempt (" + phase + "), a state file was already written under the TSDB dir: " + files[0])
    if phase == "after startup":
        p.stop()
        start_or(p)
done()
