import asyncio
import threading
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableGenerator, RunnableLambda

# ---- transform: two concurrent calls with the same input are NOT coalesced
c = Counter()


def gen(it):
    c.hit()
    time.sleep(0.8)
    for x in it:
        yield x * 2


plain = RunnableGenerator(gen)
w = plain.with_coalesce()
expect = list(plain.transform(iter([1, 2])))
c.n = 0
ts, res = run_threads([lambda: list(w.transform(iter([1, 2]))) for _ in range(2)])
join_threads(ts, res)
if any(r[0] != "ok" or r[1] != expect for r in res):
    fail(f"transform(iter([1, 2])) through the wrapper must pass through unchanged: expected {expect}, got {[r[1] for r in res]!r}")
if c.n != 2:
    fail(f"2 concurrent transform() calls with equal input should pass through (run independently): expected 2 executions, observed {c.n}")

# ---- atransform
ca = Counter()


async def agen(it):
    ca.hit()
    await asyncio.sleep(0.8)
    async for x in it:
        yield x * 2


async def aiter_of(items):
    for i in items:
        yield i


async def main():
    wa = RunnableGenerator(agen).with_coalesce()

    async def one():
        return [x async for x in wa.atransform(aiter_of([1, 2]))]

    return await asyncio.gather(one(), one())


outs = runasync(main())
if outs != [[2, 4], [2, 4]]:
    fail(f"atransform(async iter [1, 2]) through the wrapper must pass through unchanged: expected [2, 4] twice, got {outs!r}")
if ca.n != 2:
    fail(f"2 concurrent atransform() calls with equal input should pass through (run independently): expected 2 executions, observed {ca.n}")

# ---- astream_events
ce = Counter()


async def af(x):
    ce.hit()
    await asyncio.sleep(0.8)
    return x * 2


async def main2():
    we = RunnableLambda(af).with_coalesce()

    async def ev():
        return [e async for e in we.astream_events(5, version="v2")]

    return await asyncio.gather(ev(), ev())


evs = runasync(main2())
for e in evs:
    kinds = {x["event"] for x in e}
    if "on_chain_start" not in kinds or not any(x["event"] == "on_chain_end" and x["data"].get("output") == 10 for x in e):
        fail(f"astream_events(5, version='v2') through the wrapper should emit on_chain_start and an on_chain_end with output 10; saw events {sorted(kinds)}")
if ce.n != 2:
    fail(f"2 concurrent astream_events() calls with equal input should pass through (run independently): expected 2 executions, observed {ce.n}")
ok()
