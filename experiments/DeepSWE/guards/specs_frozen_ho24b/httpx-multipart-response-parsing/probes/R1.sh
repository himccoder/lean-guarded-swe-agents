cd /app
PYTHONPATH=/guard/probes python - <<'PY'
import sys
from lib import *
need()
def body(b): return b"--" + b + b"\r\nX: 1\r\n\r\nhi\r\n--" + b + b"--\r\n"
cases = [
 ("plain", "multipart/mixed; boundary=abc", b"abc"),
 ("case-insensitive type+param", "Multipart/Form-Data; BOUNDARY=abc", b"abc"),
 ("MULTIPART upper", "MULTIPART/MIXED; Boundary=abc", b"abc"),
 ("quoted", 'multipart/mixed; boundary="abc"', b"abc"),
 ("SP around", "multipart/mixed; boundary= abc ", b"abc"),
 ("HTAB around", "multipart/mixed; boundary=\tabc\t", b"abc"),
 ("SP around quoted", 'multipart/mixed; boundary= "abc" ', b"abc"),
 ("last wins", "multipart/mixed; boundary=first; boundary=second", b"second"),
 ("last wins mixed case", "multipart/mixed; BOUNDARY=first; boundary=second; Boundary=third", b"third"),
 ("other params", "multipart/mixed; charset=utf-8; boundary=abc; foo=bar", b"abc"),
 ("punctuation", "multipart/mixed; boundary=a.b+c_d'(e)", b"a.b+c_d'(e)"),
 ("dashes", "multipart/mixed; boundary=----WebKit-1234", b"----WebKit-1234"),
]
for label, ct, b in cases:
    expect_parts(label, ct, body(b), [b"hi"])
PY
