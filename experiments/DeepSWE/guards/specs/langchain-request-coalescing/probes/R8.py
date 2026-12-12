import asyncio
import threading
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda

c = Counter()
gate = threading.Event()


def f(x):
    c.hit()
    gate.wait(15)
    raise ValueError("boom")


w = RunnableLambda(f).with_coalesce()
ts, res = run_threads([lambda: w.invoke(1) for _ in range(3)])
time.sleep(1.0)
gate.set()
join_threads(ts, res)
for r in res:
    if r[0] != "err" or not isinstance(r[1], ValueError):
        fail(f"when the shared execution of invoke(1) raises ValueError, every concurrent caller must get that error; observed {[(k, type(v).__name__) for k, v in res]}")
if c.n != 1:
    cannot(f"callers were not coalesced (ran {c.n} times)")
# fresh after an errored execution
gate.set()
try:
    w.invoke(1)
    fail("after the errored execution completed, invoke(1) must run fresh and raise again; it returned normally")
except ValueError:
    pass
if c.n != 2:
    fail(f"after the errored execution completed, the next invoke(1) must run fresh: expected 2 total executions, observed {c.n}")

ca = Counter()


async def af(x):
    ca.hit()
    await asyncio.sleep(0.8)
    raise ValueError("boom")


async def main():
    wa = RunnableLambda(af).with_coalesce()
    return await asyncio.gather(*[wa.ainvoke(1) for _ in range(3)], return_exceptions=True)


outs = runasync(main())
if not all(isinstance(o, ValueError) for o in outs):
    fail(f"when the shared execution of ainvoke(1) raises ValueError, every concurrent caller must get that error; observed {[type(o).__name__ for o in outs]}")
if ca.n != 1:
    cannot(f"async callers were not coalesced (ran {ca.n} times)")
ok()
