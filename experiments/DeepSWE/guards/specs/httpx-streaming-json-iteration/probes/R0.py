import sys
sys.path.insert(0, "/app")
import asyncio, httpx
r = httpx.Response(200, json=[1, 2])
if not hasattr(r, "iter_json") or not hasattr(r, "aiter_json"):
    print("Response.iter_json() / Response.aiter_json() do not exist")
    sys.exit(1)
try:
    got = list(r.iter_json())
except BaseException as e:
    print(f"list(Response(200, json=[1, 2]).iter_json()) raised {type(e).__name__}: {e}")
    sys.exit(1)
if got != [1, 2]:
    print(f"list(Response(200, json=[1, 2]).iter_json()) expected [1, 2], got {got!r}")
    sys.exit(1)
async def go():
    return [x async for x in httpx.Response(200, json=[1, 2]).aiter_json()]
try:
    got = asyncio.run(go())
except BaseException as e:
    print(f"aiter_json() over Response(200, json=[1, 2]) raised {type(e).__name__}: {e}")
    sys.exit(1)
if got != [1, 2]:
    print(f"aiter_json() over Response(200, json=[1, 2]) expected [1, 2], got {got!r}")
    sys.exit(1)
print("ok")
