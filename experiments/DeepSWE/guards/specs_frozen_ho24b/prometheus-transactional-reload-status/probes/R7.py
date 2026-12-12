from h import *
require_binary()
p = Prom("r7", cfg=config(31))
start_or(p)
write_atomic(p.cfgpath, "global: [unclosed\n")
code, st, changed = p.attempt("http")
files = p.state_files()
if not changed or not files:
    skip("precondition failed: could not produce a persisted state file (outcome recorded=%s, files=%s)" % (changed, files))
sf = files[0]
write_atomic(p.cfgpath, config(31))
cases = [
    ("garbage bytes", lambda: open(sf, "wb").write(b"\x00\xff{not json at all")),
    ("truncated JSON", lambda: open(sf, "wb").write(open(sf, "rb").read()[:12])),
    ("empty file", lambda: open(sf, "wb").write(b"")),
    ("missing file", lambda: os.remove(sf)),
]
for name, corrupt in cases:
    p.stop()
    corrupt()
    e = p.start()
    if e:
        fail("startup with a persisted reload state that is %s failed: %s" % (name, e[:250]))
    code, d, body = p.raw_state()
    if code != 200 or not isinstance(d, dict):
        fail("with a persisted reload state that is %s, GET /api/v1/status/reload returned HTTP %s (expected 200 JSON): %.120s" % (name, code, body))
    miss = [k for k in KEYS if k not in d]
    if miss:
        fail("with a persisted reload state that is %s, the response lacks fields %s" % (name, ", ".join(miss)))
    write_atomic(p.cfgpath, config(32))
    c, st, changed = p.attempt("http")
    if c != 200 or not changed or st.get("last_reload_successful") is not True:
        fail("with a persisted reload state that is %s, a following valid reload did not record a successful outcome (HTTP %s, updated=%s)" % (name, c, changed))
    files = p.state_files()
    if not files:
        fail("with a persisted reload state that is %s, the next reload did not write a new state file" % name)
    sf = files[0]
    write_atomic(p.cfgpath, config(31))
done()
