import sys
sys.path.insert(0, "/app")
import asyncio, json, httpx
fails = []
def chk(cond, msg):
    if not cond:
        fails.append(msg)
class SS(httpx.SyncByteStream):
    def __init__(s, c): s.c = c
    def __iter__(s): yield from s.c
class AS(httpx.AsyncByteStream):
    def __init__(s, c): s.c = c
    async def __aiter__(s):
        for x in s.c: yield x
H = {"content-type": "application/json"}
r = httpx.Response(200, json={"a": [1, 2]}); chk(r.json() == {"a": [1, 2]}, "Response(json=...).json() changed")
r = httpx.Response(200, headers=H, content=b'[1, 2]'); chk(r.json() == [1, 2] and r.text == "[1, 2]", "in-memory .json()/.text changed")
r = httpx.Response(200, headers=H, stream=SS([b'{"a"', b': 1}'])); r.read(); chk(r.json() == {"a": 1} and r.is_closed, "streaming read() then .json() changed")
r = httpx.Response(200, headers=H, stream=SS([b'a', b'b']))
chk(list(r.iter_bytes()) == [b'a', b'b'] and r.is_closed, "streaming iter_bytes() changed")
try: list(r.iter_bytes()); fails.append("second iter_bytes()/iter_raw() on a consumed stream no longer raises StreamConsumed")
except httpx.StreamConsumed: pass
except BaseException as e: fails.append(f"second iter_bytes() raised {type(e).__name__}, expected StreamConsumed")
r = httpx.Response(200, headers={"content-type": "text/plain; charset=utf-8"}, stream=SS(["x\n".encode(), "é\n".encode()]))
chk(list(r.iter_lines()) == ["x", "é"], "streaming iter_lines() changed")
r = httpx.Response(200, headers=H, content=b'[1]')
chk(list(r.iter_bytes()) == [b'[1]'] and list(r.iter_bytes()) == [b'[1]'] and list(r.iter_text()) == ['[1]'], "in-memory iter_bytes()/iter_text() repeatability changed")
async def ago():
    r = httpx.Response(200, headers=H, stream=AS([b'[1', b']']))
    chk(await r.aread() == b'[1]' and r.json() == [1] and r.is_closed, "async aread() then .json() changed")
    r = httpx.Response(200, headers=H, stream=AS([b'q']))
    chk([c async for c in r.aiter_bytes()] == [b'q'], "async aiter_bytes changed")
    try:
        [c async for c in r.aiter_bytes()]; fails.append("second aiter_bytes() no longer raises StreamConsumed")
    except httpx.StreamConsumed: pass
    except BaseException as e: fails.append(f"second aiter_bytes() raised {type(e).__name__}, expected StreamConsumed")
asyncio.run(ago())
# unchanged exports / exception hierarchy
chk(issubclass(httpx.DecodingError, httpx.RequestError) and issubclass(httpx.StreamConsumed, httpx.StreamError), "exception hierarchy changed")
# if the feature exists, using it must not disturb the other accessors of an in-memory response
r = httpx.Response(200, headers={"content-type": "application/json; charset=utf-8"}, content='["é"]'.encode())
if hasattr(r, "iter_json"):
    try:
        list(r.iter_json())
    except BaseException:
        pass
    chk(r.json() == ["é"] and r.text == '["é"]' and r.content == '["é"]'.encode(), "after iter_json(), .json()/.text/.content of an in-memory response changed")
    chk(list(r.iter_bytes()) == ['["é"]'.encode()], "after iter_json(), iter_bytes() of an in-memory response changed")
if fails:
    for f in fails[:5]: print(f)
    sys.exit(1)
print("ok")
