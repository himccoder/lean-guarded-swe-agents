from h import *
import json as _json
require_binary()


def read_state_file(p, ctx):
    files = p.state_files()
    if not files:
        fail("%s: no JSON state file containing last_reload_id was found under the TSDB storage dir %s" % (ctx, p.data))
    good = []
    for f in files:
        try:
            j = _json.load(open(f))
        except Exception:
            continue
        if isinstance(j, dict) and "last_reload_id" in j:
            good.append((f, j))
    if not good:
        fail("%s: file %s mentions last_reload_id but is not a valid JSON object" % (ctx, files[0]))
    return good[0]


def check_file(p, st, ctx):
    f, j = read_state_file(p, ctx)
    for k in ("last_reload_id", "last_reload_successful", "error_category"):
        if k not in j:
            fail("%s: persisted JSON %s lacks field %s" % (ctx, os.path.relpath(f, p.data), k))
        if j[k] != st.get(k):
            fail("%s: persisted JSON %s has %s=%r but GET /api/v1/status/reload has %r" % (ctx, os.path.relpath(f, p.data), k, j[k], st.get(k)))


p = Prom("r6", cfg=config(31))
start_or(p)
write_atomic(p.cfgpath, "global: [unclosed\n")
code, st, changed = p.attempt("http")
if not changed:
    fail("failed reload (load error) did not update the recorded outcome")
check_file(p, st, "after a load_error attempt")
write_atomic(p.cfgpath, config(33))
code, st, changed = p.attempt("http")
if not changed or st.get("last_reload_successful") is not True:
    fail("a successful reload after a failure did not update the recorded outcome (changed=%s, successful=%r)" % (changed, st.get("last_reload_successful")))
check_file(p, st, "after a later successful attempt (the file must hold the MOST RECENT outcome)")
write_atomic(p.cfgpath, config(44, qlog="/nonexistent_guard_dir/q.log"))
code, st, changed = p.attempt("http")
if not changed or st.get("error_category") != "apply_error":
    skip("precondition failed: apply failure scenario gave changed=%s category=%r" % (changed, st.get("error_category")))
check_file(p, st, "after an apply_error attempt")
last = {k: st[k] for k in ("last_reload_id", "last_reload_successful", "error_category")}
# restart on the same storage dir
p.stop()
write_atomic(p.cfgpath, config(31))
e = p.start()
if e:
    fail("restart with the persisted reload state failed: " + e[:300])
st2 = p.state()
for k, v in last.items():
    if st2.get(k) != v:
        fail("after restart, GET /api/v1/status/reload has %s=%r; expected the last outcome from before the restart (%r)" % (k, st2.get(k), v))
# still updates after a restart
write_atomic(p.cfgpath, config(32))
code, st3, changed = p.attempt("http")
if not changed or st3.get("last_reload_successful") is not True:
    fail("after restart, a successful reload did not update the recorded outcome (changed=%s)" % changed)
check_file(p, st3, "after a reload following a restart")
done()
