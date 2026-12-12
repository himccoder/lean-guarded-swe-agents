cd /app
python - <<'PY'
import sys, httpx
def fail(m): print(m); sys.exit(1)
msg = b"--b\r\n\r\nhi\r\n--b--\r\n"
ct = {"content-type": "multipart/mixed; boundary=b"}
r = httpx.Response(200, headers=ct, content=msg)
if r.content != msg or r.text != msg.decode() or b"".join(r.iter_bytes()) != msg or list(r.iter_lines())[0] != "--b":
    fail("existing Response.content/text/iter_bytes/iter_lines behaviour on a multipart/mixed response changed")
r = httpx.Response(200, headers=ct, content=iter([msg[:5], msg[5:]]))
if b"".join(r.iter_raw()) != msg or not r.is_closed:
    fail("existing streaming Response.iter_raw behaviour changed")
try:
    list(r.iter_bytes()); fail("second iter_bytes on a consumed streaming response must raise httpx.StreamConsumed")
except httpx.StreamConsumed:
    pass
r = httpx.Response(200, headers=ct, content=iter([msg]))
r.read()
if r.content != msg or b"".join(r.iter_bytes()) != msg:
    fail("existing Response.read()/iter_bytes after read changed")
# request-side multipart encoding is unchanged
def echo(request):
    return httpx.Response(200, content=request.content, headers={"x-ct": request.headers["content-type"]})
with httpx.Client(transport=httpx.MockTransport(echo)) as cl:
    resp = cl.post("http://example.org/", data={"k": "v"}, files={"f": ("a.txt", b"hello", "text/plain")})
    boundary = resp.headers["x-ct"].split("boundary=")[1].encode()
    body = resp.content
    if not resp.headers["x-ct"].startswith("multipart/form-data; boundary="):
        fail("request Content-Type for files= changed: %r" % resp.headers["x-ct"])
    for needle in (b"--" + boundary + b"\r\n", b'Content-Disposition: form-data; name="k"\r\n\r\nv\r\n',
                   b'Content-Disposition: form-data; name="f"; filename="a.txt"\r\nContent-Type: text/plain\r\n\r\nhello\r\n',
                   b"--" + boundary + b"--\r\n"):
        if needle not in body:
            fail("request multipart body no longer contains %r: %r" % (needle, body))
h = httpx.Headers([("X-A", "1"), ("x-a", "2")])
if h.get_list("x-a") != ["1", "2"] or h["X-A"] != "1, 2":
    fail("existing httpx.Headers duplicate handling changed")
import httpx as _h
if _h.__all__ != sorted((m for m in vars(_h) if not m.startswith("_") or m in ("__description__", "__title__", "__version__")), key=str.casefold):
    fail("httpx.__all__ is no longer sorted/complete relative to the module namespace")
PY
