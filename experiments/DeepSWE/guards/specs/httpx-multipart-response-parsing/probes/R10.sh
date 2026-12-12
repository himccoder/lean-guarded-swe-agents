cd /app
PYTHONPATH=/guard/probes python - <<'PY'
import asyncio
from lib import *
need()
CT = "multipart/mixed; boundary=b"
msg = b"--b\r\nX: 1\r\nX: 2\r\n\r\none\r\n--b\r\n\r\ntwo\r\n--b--\r\n"
def s(parts): return [(p.headers.multi_items(), p.content) for p in parts]
def it(r): return s(list(r.iter_multipart()))
# in-memory body: repeatable (sync)
r = make(CT, msg, "mem")
a, b, c = it(r), it(r), it(r)
if not a or a != b or b != c or [x[1] for x in a] != [b"one", b"two"]:
    fail("in-memory response: iter_multipart must be repeatable; got %r then %r" % (a, b))
# streaming body that was read() first is in memory: repeatable
r = make(CT, msg, "stream", 3)
r.read()
a, b = it(r), it(r)
if not a or a != b or [x[1] for x in a] != [b"one", b"two"]:
    fail("streaming response after response.read(): iter_multipart must be repeatable; got %r then %r" % (a, b))
# via client.get (body read by the client)
def handler(request): return httpx.Response(200, headers={"content-type": CT}, content=msg)
with httpx.Client(transport=httpx.MockTransport(handler)) as cl:
    r = cl.get("http://example.org/")
    a, b = it(r), it(r)
    if not a or a != b:
        fail("client.get response: iter_multipart must be repeatable; got %r then %r" % (a, b))
async def go():
    r = make(CT, msg, "mem")
    async def ait(r): return s([p async for p in r.aiter_multipart()])
    a, b = await ait(r), await ait(r)
    if not a or a != b or [x[1] for x in a] != [b"one", b"two"]:
        fail("async in-memory response: aiter_multipart must be repeatable; got %r then %r" % (a, b))
    r = make(CT, msg, "stream", 3, aio=True)
    await r.aread()
    a, b = await ait(r), await ait(r)
    if not a or a != b:
        fail("async streaming response after aread(): aiter_multipart must be repeatable; got %r then %r" % (a, b))
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as cl:
        r = await cl.get("http://example.org/")
        a, b = await ait(r), await ait(r)
        if not a or a != b:
            fail("async client.get response: aiter_multipart must be repeatable; got %r then %r" % (a, b))
    # in-memory body is available to both sync and async iteration
    r = make(CT, msg, "mem")
    if it(r) != await ait(r):
        fail("in-memory response: sync and async multipart iteration disagree")
asyncio.run(go())
# round trip of httpx's own multipart request encoding (existing feature) through the new parser
def echo(request):
    return httpx.Response(200, headers={"content-type": request.headers["content-type"]}, content=request.content)
with httpx.Client(transport=httpx.MockTransport(echo)) as cl:
    r = cl.post("http://example.org/", data={"k": "v"}, files={"f": ("a.txt", b"hi there", "text/plain")})
    parts = list(r.iter_multipart())
    got = sorted(p.content for p in parts)
    if got != [b"hi there", b"v"]:
        fail("round trip of an httpx multipart/form-data request body: expected part contents [b'hi there', b'v'], got %r" % got)
    names = sorted(p.headers.get("content-disposition", "") for p in parts)
    if not all("form-data" in n for n in names) or not any('filename="a.txt"' in n for n in names):
        fail("round trip: expected Content-Disposition form-data headers incl. filename=\"a.txt\", got %r" % names)
PY
