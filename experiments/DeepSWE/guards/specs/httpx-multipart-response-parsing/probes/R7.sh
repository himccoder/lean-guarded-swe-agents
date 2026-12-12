cd /app
PYTHONPATH=/guard/probes python - <<'PY'
from lib import *
need()
CT = "multipart/mixed; boundary=b"
bad = [
 ("no colon", b"NoColonHere"),
 ("no colon after valid header", b"X: 1\r\nNoColonHere"),
 ("empty name", b": value"),
 ("empty name after valid header", b"X: 1\r\n: value"),
 ("leading SP on first header line", b" X: 1"),
 ("leading HTAB on first header line", b"\tX: 1"),
 ("continuation line only SP", b"X: 1\r\n  "),
 ("continuation line only HTAB", b"X: 1\r\n\t"),
 ("whitespace-only line after continuation", b"X: 1\r\n two\r\n \t "),
]
for label, hdr in bad:
    expect_err(label, CT, b"--b\r\n" + hdr + b"\r\n\r\nhi\r\n--b--\r\n")
    expect_err(label + " (LF)", CT, (b"--b\n" + hdr + b"\n\nhi\n--b--\n").replace(b"\r\n", b"\n"))
    expect_err(label + " (2nd part)", CT, b"--b\r\n\r\nok\r\n--b\r\n" + hdr + b"\r\n\r\nhi\r\n--b--\r\n")
PY
