cd /app
PYTHONPATH=/guard/probes python - <<'PY'
from lib import *
need()
CT = "multipart/mixed; boundary=b"
for name, T in (("CRLF", b"\r\n"), ("LF", b"\n"), ("CR", b"\r")):
    bodies = [b"line1" + T + b"line2" + T,      # ends with a blank line: only the last terminator is dropped
              b"a",
              b"x" + T + T + T + b"y",           # blank lines inside
              b"-" + T + b"--" + T + b"---a"]    # dash lines that are not delimiters
    msg = b""
    for b in bodies:
        msg += b"--b" + T + b"Content-Type: application/octet-stream" + T + T + b + T
    msg += b"--b--" + T
    expect_parts(name + " bodies", CT, msg, bodies, chunk=5)
# binary content, every byte value (lone CR/LF inside the body are content)
binary = bytes(range(256)) * 3
for name, T in (("CRLF", b"\r\n"), ("LF", b"\n")):
    msg = b"--b" + T + b"X: 1" + T + T + binary + T + b"--b" + T + T + b"after" + T + b"--b--" + T
    expect_parts(name + " binary body", CT, msg, [binary, b"after"], chunk=64)
# a long body
big = b"".join(b"line %d of the body\r\n" % i for i in range(8000)) + b"end"
msg = b"--b\r\nX: 1\r\n\r\n" + big + b"\r\n--b--\r\n"
expect_parts("large body", CT, msg, [big], chunk=1000)
# many parts
msg = b"".join(b"--b\r\nX: %d\r\n\r\npart-%d\r\n" % (i, i) for i in range(200)) + b"--b--\r\n"
expect_parts("200 parts", CT, msg, [b"part-%d" % i for i in range(200)], chunk=37)
PY
