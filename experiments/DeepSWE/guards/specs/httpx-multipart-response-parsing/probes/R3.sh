cd /app
PYTHONPATH=/guard/probes python - <<'PY'
from lib import *
need()
CT = "multipart/mixed; boundary=b"
for name, T in (("LF", b"\n"), ("CRLF", b"\r\n"), ("CR", b"\r")):
    msg = (b"preamble" + T + b"--b" + T + b"X: 1" + T + b"Y: 2" + T + T + b"line1" + T + b"line2" + T +
           b"--b" + T + T + b"second" + T + b"--b--" + T + b"epilogue" + T)
    exp = [b"line1" + T + b"line2", b"second"]
    # whole, and every chunk size from 1..9 (CRLF split across chunks included)
    for ch in (None, 1, 2, 3, 4, 5, 7, 9):
        for lab, (k, v) in (("sync/stream", run_sync(CT, msg, "stream", ch)), ("async/stream", run_async(CT, msg, "stream", ch))):
            if k == "err":
                fail("%s terminators, body split in %s-byte chunks [%s]: expected contents %r, got %s: %s" % (name, ch, lab, exp, type(v).__name__, v))
            if [p.content for p in v] != exp or [dict(p.headers.items()) for p in v][0] != {"x": "1", "y": "2"}:
                fail("%s terminators, body split in %s-byte chunks [%s]: expected contents %r headers x=1,y=2, got %r %r" % (name, ch, lab, exp, [p.content for p in v], [dict(p.headers.items()) for p in v]))
    expect_parts(name + " in memory", CT, msg, exp)
# CRLF split exactly between CR and LF at every position of the delimiters/header block
msg = b"--b\r\nX: 1\r\n\r\nhi\r\n--b--\r\n"
for i in range(1, len(msg)):
    chunks = [msg[:i], msg[i:]]
    r = httpx.Response(200, headers=hdrs(CT), content=iter(chunks))
    try:
        got = [p.content for p in r.iter_multipart()]
    except Exception as e:
        fail("CRLF body split into %r: expected [b'hi'], got %s: %s" % (chunks, type(e).__name__, e))
    if got != [b"hi"]:
        fail("CRLF body split into %r: expected [b'hi'], got %r" % (chunks, got))
PY
