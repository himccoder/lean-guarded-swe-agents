import asyncio
import threading
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda

# --- sync invoke: N concurrent callers with the same input -> one execution
c = Counter()
gate = threading.Event()


def f(x):
    c.hit(x)
    gate.wait(15)
    return x * 2


w = RunnableLambda(f).with_coalesce()
N = 5
ts, res = run_threads([lambda: w.invoke(7) for _ in range(N)])
time.sleep(1.0)
gate.set()
join_threads(ts, res)
bad = [r for r in res if r[0] != "ok" or r[1] != 14]
if bad:
    fail(f"{N} concurrent invoke(7) callers: every caller should receive 14; got {[r[1] for r in res]!r}")
if c.n != 1:
    fail(f"{N} concurrent invoke(7) calls on one with_coalesce() wrapper ran the underlying runnable {c.n} times; expected 1")
# once complete, the next call runs fresh
if w.invoke(7) != 14 or c.n != 2:
    fail(f"after the coalesced execution completed, invoke(7) must run fresh: expected 2 executions total, observed {c.n}")

# --- async ainvoke
ca = Counter()


async def af(x):
    ca.hit(x)
    await asyncio.sleep(0.8)
    return x + 100


wa = RunnableLambda(af).with_coalesce()


async def main():
    out = await asyncio.gather(*[wa.ainvoke(1) for _ in range(N)])
    first = ca.n
    again = await wa.ainvoke(1)
    return out, first, again


out, first, again = runasync(main())
if out != [101] * N:
    fail(f"{N} concurrent ainvoke(1) callers: every caller should receive 101; got {out!r}")
if first != 1:
    fail(f"{N} concurrent ainvoke(1) calls ran the underlying async function {first} times; expected 1")
if again != 101 or ca.n != 2:
    fail(f"after completion ainvoke(1) must run fresh: expected 2 executions total, observed {ca.n}")
ok()
