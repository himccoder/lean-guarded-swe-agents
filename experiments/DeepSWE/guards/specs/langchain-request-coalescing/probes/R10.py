import asyncio
import inspect
import threading
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda

# stats visible and settled after normal use
c = Counter()
gate = threading.Event()


def f(x):
    c.hit()
    gate.wait(15)
    return x


w = RunnableLambda(f).with_coalesce()
ts, res = run_threads([lambda: w.invoke(1) for _ in range(3)])
time.sleep(1.0)
mid = w.coalesce_info()
gate.set()
join_threads(ts, res)
end = w.coalesce_info()
for nm in ("active", "coalesced", "total"):
    if not isinstance(getattr(end, nm, None), int):
        fail(f"coalesce_info().{nm} must be an int; got {end!r}")
if end.active != 0:
    fail(f"after all callers finished, coalesce_info().active must be 0; got {end!r}")
if c.n == 1 and mid.active < 1:
    fail(f"while one execution was in flight, coalesce_info().active must be >= 1; got {mid!r}")

# coalesce_clear resets stats
w.coalesce_clear()
z = w.coalesce_info()
if (z.active, z.coalesced, z.total) != (0, 0, 0):
    fail(f"after coalesce_clear(), coalesce_info() must be reset to active=0, coalesced=0, total=0; got {z!r}")


# coalesce_clear cancels waiters with asyncio.CancelledError
async def main():
    release = asyncio.Event()
    n = Counter()

    async def af(x):
        n.hit()
        await release.wait()
        return x

    wa = RunnableLambda(af).with_coalesce()
    leader = asyncio.create_task(wa.ainvoke(1))
    await asyncio.sleep(0.3)
    followers = [asyncio.create_task(wa.ainvoke(1)) for _ in range(2)]
    await asyncio.sleep(0.5)
    if n.n != 1:
        return "skip", f"callers were not coalesced (ran {n.n} times)"
    r = wa.coalesce_clear()
    if inspect.isawaitable(r):
        await r
    info = wa.coalesce_info()
    done, pending = await asyncio.wait(followers, timeout=5)
    release.set()
    await asyncio.wait([leader], timeout=5)
    if pending:
        for p in pending:
            p.cancel()
        return "fail", "coalesce_clear() did not wake the 2 waiting ainvoke callers (they are still blocked after 5 s)"
    bad = []
    for t in followers:
        if not t.cancelled():
            exc = None if t.cancelled() else t.exception()
            bad.append(repr(exc) if exc else "returned a result")
    if bad:
        return "fail", f"coalesce_clear() must cancel waiters with asyncio.CancelledError; waiting callers ended with: {bad}"
    if (info.active, info.coalesced, info.total) != (0, 0, 0):
        return "fail", f"coalesce_info() right after coalesce_clear() must be active=0, coalesced=0, total=0; got {info!r}"
    return "ok", ""


kind, msg = runasync(main())
if kind == "skip":
    cannot(msg)
if kind == "fail":
    fail(msg)
ok()
