cd /app
PYTHONPATH=/guard/probes python - <<'PY'
from lib import *
need()
CT = "multipart/mixed; boundary=b"
# optional trailing SP/HTAB on delimiter lines
expect_parts("trailing SP/HTAB", CT, b"--b \t\r\nX: 1\r\n\r\none\r\n--b  \r\n\r\ntwo\r\n--b--\t \r\n", [b"one", b"two"])
expect_parts("trailing SP/HTAB LF", CT, b"--b \n\none\n--b\t\n\ntwo\n--b-- \n", [b"one", b"two"])
# boundary-like non-delimiter lines inside a part are content
inner = b"--bX\r\n--b x\r\n--b-\r\n --b\r\n--B\r\n--b-- y\r\n--b---\r\nx--b"
expect_parts("boundary-like lines in body", CT, b"--b\r\n\r\n" + inner + b"\r\n--b--\r\n", [inner])
expect_parts("boundary-like lines in later part", CT, b"--b\r\n\r\nfirst\r\n--b\r\nX: 1\r\n\r\n" + inner + b"\r\n--b--\r\n", [b"first", inner])
# in the preamble (not the first line) they are ignored
expect_parts("boundary-like line in preamble", CT, b"preamble\r\n--bX\r\n--b-\r\n--b\r\n\r\nhi\r\n--b--\r\n", [b"hi"])
# message starting with a non-exact line beginning --boundary
for first in (b"--bX", b"--b x", b"--b-", b"--b--x", b"--b---", b"--b\x00", b"--bb"):
    expect_err("first line %r" % first, CT, first + b"\r\n--b\r\n\r\nhi\r\n--b--\r\n")
    expect_err("first line %r (LF)" % first, CT, first + b"\n--b\n\nhi\n--b--\n")
PY
