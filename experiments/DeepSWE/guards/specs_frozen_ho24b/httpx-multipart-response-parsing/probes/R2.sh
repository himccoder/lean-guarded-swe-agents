cd /app
PYTHONPATH=/guard/probes python - <<'PY'
import sys
from lib import *
need()
def body(b): return b"--" + b + b"\r\nX: 1\r\n\r\nhi\r\n--" + b + b"--\r\n"
good = body(b"abc")
cases = [
 ("empty boundary", b"multipart/mixed; boundary=", good),
 ("empty quoted boundary", b'multipart/mixed; boundary=""', good),
 ("blank boundary (spaces)", b"multipart/mixed; boundary=  ", good),
 ("non-ASCII boundary", "multipart/mixed; boundary=é".encode("utf-8"), body("é".encode("utf-8"))),
 ("starts with =", b"multipart/mixed; boundary==abc", body(b"=abc")),
 ("NUL in boundary", b"multipart/mixed; boundary=a\x00b", body(b"a\x00b")),
 ("NUL in quoted boundary", b'multipart/mixed; boundary="a\x00b"', body(b"a\x00b")),
 ("LF at end of header", b"multipart/mixed; boundary=abc\n", good),
 ("CR in boundary", b"multipart/mixed; boundary=a\rbc", body(b"a\rbc")),
 ("CRLF fold after boundary", b"multipart/mixed; boundary=abc\r\n x", good),
 ("CR/LF in earlier param", b'multipart/mixed; foo="a\nb"; boundary=abc', good),
 ("last boundary invalid (empty), earlier valid", b"multipart/mixed; boundary=abc; boundary=", good),
 ("empty subtype", b"multipart/; boundary=abc", good),
 ("empty subtype no params", b"multipart/", good),
 ("not multipart", b"text/plain; boundary=abc", good),
 ("application/json with boundary", b"application/json; boundary=abc", good),
 ("no boundary param", b"multipart/mixed", good),
 ("no boundary param, other", b"multipart/mixed; charset=utf-8", good),
 ("no content-type", None, good),
]
for label, ct, b in cases:
    expect_err(label, ct, b)
PY
