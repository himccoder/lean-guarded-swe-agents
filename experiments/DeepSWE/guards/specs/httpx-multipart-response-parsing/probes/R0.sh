cd /app
PYTHONPATH=/guard/probes python - <<'PY'
import sys, asyncio, httpx
for n in ("iter_multipart", "aiter_multipart"):
    if not hasattr(httpx.Response, n):
        print("httpx.Response.%s is missing" % n); sys.exit(1)
if not hasattr(httpx, "MultipartPart"):
    print("httpx.MultipartPart is missing"); sys.exit(1)
if "MultipartPart" not in httpx.__all__:
    print("httpx.MultipartPart is not listed in httpx.__all__"); sys.exit(1)
try:
    p = httpx.MultipartPart(headers=httpx.Headers({"x": "1"}), content=b"abc")
    assert p.headers["x"] == "1" and p.content == b"abc"
except Exception as e:
    print("httpx.MultipartPart(headers=..., content=...) cannot be built/read: %r" % (e,)); sys.exit(1)
body = b"--b\r\nContent-Type: text/plain\r\nX-A: 1\r\n\r\nhello\r\n--b\r\n\r\nworld\r\n--b--\r\n"
r = httpx.Response(200, headers={"content-type": "multipart/mixed; boundary=b"}, content=body)
try:
    parts = list(r.iter_multipart())
except Exception as e:
    print("iter_multipart on a simple 2-part multipart/mixed body raised %s: %s" % (type(e).__name__, e)); sys.exit(1)
if [x.content for x in parts] != [b"hello", b"world"] or not all(isinstance(x, httpx.MultipartPart) for x in parts):
    print("iter_multipart: expected two MultipartPart with contents [b'hello', b'world'], got %r" % ([getattr(x, 'content', x) for x in parts],)); sys.exit(1)
if not isinstance(parts[0].headers, httpx.Headers) or parts[0].headers.get("x-a") != "1" or parts[0].headers.get("content-type") != "text/plain":
    print("first part headers expected Content-Type: text/plain and X-A: 1 as httpx.Headers, got %r" % (parts[0].headers,)); sys.exit(1)
if len(parts[1].headers) != 0:
    print("second part has no header lines but headers is %r" % (parts[1].headers,)); sys.exit(1)
async def go():
    r = httpx.Response(200, headers={"content-type": "multipart/mixed; boundary=b"}, content=body)
    return [x async for x in r.aiter_multipart()]
try:
    ap = asyncio.run(go())
except Exception as e:
    print("aiter_multipart on the same simple body raised %s: %s" % (type(e).__name__, e)); sys.exit(1)
if [x.content for x in ap] != [b"hello", b"world"]:
    print("aiter_multipart: expected contents [b'hello', b'world'], got %r" % ([x.content for x in ap],)); sys.exit(1)
PY
