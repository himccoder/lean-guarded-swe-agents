cd /app
PYTHONPATH=/guard/probes python - <<'PY'
from lib import *
need()
CT = "multipart/mixed; boundary=b"
for name, T in (("CRLF", b"\r\n"), ("LF", b"\n")):
    msg = (b"--b" + T + b"X-A: one" + T + b" two" + T + b"\tthree" + T + b"X-B: b" + T + b"x-dup: 1" + T + b"X-Dup: 2" + T +
           b"X-DUP: 3" + T + b"X-T: 12:30:00" + T + b"X-C:v" + T + T + b"body" + T + b"--b" + T + T + b"nohdr" + T + b"--b--" + T)
    for lab, (k, v) in runs(CT, msg, 3):
        if k == "err":
            fail("%s [%s]: header block with continuations/duplicates raised %s: %s" % (name, lab, type(v).__name__, v))
        if len(v) != 2 or [p.content for p in v] != [b"body", b"nohdr"]:
            fail("%s [%s]: expected 2 parts with contents [b'body', b'nohdr'], got %r" % (name, lab, [p.content for p in v]))
        h = v[0].headers
        if not isinstance(h, httpx.Headers):
            fail("part.headers must be httpx.Headers, got %r" % type(h))
        xa = h.get("x-a")
        if xa is None or "\r" in xa or "\n" in xa or not ("one" in xa and "two" in xa and "three" in xa) or not (xa.index("one") < xa.index("two") < xa.index("three")):
            fail("%s [%s]: continuation lines (SP/TAB + text) must be appended to the previous header: expected X-A to contain one, two, three in order, got %r" % (name, lab, xa))
        if h.get("x-b", "").strip() != "b":
            fail("%s [%s]: expected X-B == 'b' (continuations belong to X-A), got %r" % (name, lab, h.get("x-b")))
        dup = [x.strip() for x in h.get_list("x-dup")]
        if dup != ["1", "2", "3"]:
            fail("%s [%s]: duplicate headers must be preserved: expected get_list('x-dup') == ['1','2','3'], got %r" % (name, lab, dup))
        if h.get("x-t", "").strip() != "12:30:00" or h.get("x-c", "").strip() != "v":
            fail("%s [%s]: expected X-T '12:30:00' and X-C 'v', got %r and %r" % (name, lab, h.get("x-t"), h.get("x-c")))
        if len(h.multi_items()) != 7:
            fail("%s [%s]: expected 7 header entries (X-A, X-B, 3x x-dup, X-T, X-C), got %r" % (name, lab, h.multi_items()))
        if len(v[1].headers) != 0:
            fail("%s [%s]: a part whose first line after the delimiter is blank has no headers, got %r" % (name, lab, v[1].headers.multi_items()))
PY
