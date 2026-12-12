cd /app
PYTHONPATH=/guard/probes python - <<'PY'
import asyncio
from lib import *
need()
CT = "multipart/mixed; boundary=b"
msg = b"--b\r\nX: 1\r\n\r\none\r\n--b\r\n\r\ntwo\r\n--b--\r\n"
def check_second(label, fn):
    try:
        fn()
    except httpx.StreamConsumed:
        return
    except Exception as e:
        fail("%s: second multipart iteration of a streaming response expected httpx.StreamConsumed, got %s: %s" % (label, type(e).__name__, e))
    fail("%s: second multipart iteration of a streaming response expected httpx.StreamConsumed, but it did not raise" % label)

# sync, streaming
r = make(CT, msg, "stream", 4)
got = [p.content for p in r.iter_multipart()]
if got != [b"one", b"two"]:
    fail("sync streaming: expected [b'one', b'two'], got %r" % got)
if not r.is_closed:
    fail("sync streaming: response.is_closed should be True after multipart iteration finished")
check_second("sync streaming", lambda: list(r.iter_multipart()))
# async, streaming
async def go():
    r = make(CT, msg, "stream", 4, aio=True)
    got = [p.content async for p in r.aiter_multipart()]
    if got != [b"one", b"two"]:
        fail("async streaming: expected [b'one', b'two'], got %r" % got)
    if not r.is_closed:
        fail("async streaming: response.is_closed should be True after multipart iteration finished")
    try:
        [p async for p in r.aiter_multipart()]
    except httpx.StreamConsumed:
        return
    except Exception as e:
        fail("async streaming: second iteration expected httpx.StreamConsumed, got %s: %s" % (type(e).__name__, e))
    fail("async streaming: second multipart iteration expected httpx.StreamConsumed, but it did not raise")
asyncio.run(go())
# through a client, streaming
def handler(request):
    return httpx.Response(200, headers={"content-type": CT}, content=iter([msg[:7], msg[7:]]))
with httpx.Client(transport=httpx.MockTransport(handler)) as c:
    with c.stream("GET", "http://example.org/") as resp:
        got = [p.content for p in resp.iter_multipart()]
        if got != [b"one", b"two"]:
            fail("client.stream: expected [b'one', b'two'], got %r" % got)
        if not resp.is_closed:
            fail("client.stream: response should be closed after multipart iteration")
        check_second("client.stream", lambda: list(resp.iter_multipart()))
async def ahandler(request):
    async def g():
        yield msg[:7]; yield msg[7:]
    return httpx.Response(200, headers={"content-type": CT}, content=g())
async def go2():
    async with httpx.AsyncClient(transport=httpx.MockTransport(ahandler)) as c:
        async with c.stream("GET", "http://example.org/") as resp:
            got = [p.content async for p in resp.aiter_multipart()]
            if got != [b"one", b"two"]:
                fail("async client.stream: expected [b'one', b'two'], got %r" % got)
            if not resp.is_closed:
                fail("async client.stream: response should be closed after multipart iteration")
            try:
                [p async for p in resp.aiter_multipart()]
            except httpx.StreamConsumed:
                return
            except Exception as e:
                fail("async client.stream: second iteration expected StreamConsumed, got %s: %s" % (type(e).__name__, e))
            fail("async client.stream: second iteration expected StreamConsumed, but it did not raise")
asyncio.run(go2())
PY
