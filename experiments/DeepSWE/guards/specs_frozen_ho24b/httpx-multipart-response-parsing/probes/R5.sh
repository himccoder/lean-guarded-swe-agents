cd /app
PYTHONPATH=/guard/probes python - <<'PY'
from lib import *
need()
CT = "multipart/mixed; boundary=b"
expect_parts("preamble+epilogue ignored", CT,
    b"This is a preamble.\r\n\r\nmore text\r\n--b\r\nX: 1\r\n\r\nhi\r\n--b--\r\nepilogue line\r\n\xff\x00 junk\r\n", [b"hi"])
expect_parts("preamble, 2 parts, epilogue", CT,
    b"\r\nfoo\r\n--b\r\n\r\none\r\n--b\r\n\r\ntwo\r\n--b--\r\ntrailing\r\n", [b"one", b"two"])
expect_parts("closing boundary only", CT, b"--b--\r\n", [])
expect_parts("closing boundary with preamble/epilogue", CT, b"pre\r\n--b--\r\npost\r\n", [])
expect_parts("closing boundary only LF", CT, b"--b--\n", [])
# no delimiter at all -> not a closing boundary -> must not silently yield zero parts
expect_err("empty body", CT, b"")
expect_err("text without any delimiter", CT, b"just some text\r\nno delimiter here\r\n")
expect_err("blank line only", CT, b"\r\n")
PY
