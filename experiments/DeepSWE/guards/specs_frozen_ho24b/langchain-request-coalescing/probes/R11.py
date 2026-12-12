import asyncio
import threading
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda
from langchain_core.runnables.coalesce import InMemoryCoalesceBackend


def scenario(make_wrappers, name):
    c = Counter()
    gate = threading.Event()

    def f(x):
        c.hit()
        gate.wait(15)
        return x * 2

    r = RunnableLambda(f)
    w1, w2 = make_wrappers(r)
    ts, res = run_threads([lambda: w1.invoke(3), lambda: w2.invoke(3)])
    time.sleep(1.0)
    gate.set()
    join_threads(ts, res)
    if any(x[0] != "ok" or x[1] != 6 for x in res):
        cannot(f"{name}: callers did not both return 6: {res!r}")
    return c.n


n = scenario(lambda r: (r.with_coalesce(), r.with_coalesce()), "separate")
if n != 2:
    fail(f"two separate with_coalesce() wrappers (no shared backend) called concurrently with the same input must coalesce independently: expected 2 executions, observed {n}")


def shared(r):
    b = InMemoryCoalesceBackend()
    return r.with_coalesce(backend=b), r.with_coalesce(backend=b)


n = scenario(shared, "shared")
if n != 1:
    fail(f"two wrappers sharing one backend, called concurrently with the same input, must share one execution: expected 1 execution, observed {n}")

# one wrapper: in-flight state is visible across methods (invoke / batch / batch_as_completed)
c = Counter()
gate = threading.Event()


def f(x):
    c.hit()
    gate.wait(15)
    return x * 2


w = RunnableLambda(f).with_coalesce()
ts, res = run_threads([lambda: w.invoke(1), lambda: w.batch([1]), lambda: list(w.batch_as_completed([1]))])
time.sleep(1.0)
gate.set()
join_threads(ts, res)
want = [2, [2], [(0, 2)]]
if [x[1] if x[0] == "ok" else x[1] for x in res] != want:
    fail(f"concurrent invoke(1), batch([1]), batch_as_completed([1]) on one wrapper: expected results {want}, got {[x[1] for x in res]!r}")
if c.n != 1:
    fail(f"concurrent invoke(1), batch([1]) and batch_as_completed([1]) on one wrapper share one backend: expected 1 execution, observed {c.n}")

# async methods share state too
ca = Counter()


async def af(x):
    ca.hit()
    await asyncio.sleep(0.8)
    return x * 2


async def main():
    wa = RunnableLambda(af).with_coalesce()

    async def bac():
        return [p async for p in wa.abatch_as_completed([1])]

    return await asyncio.gather(wa.ainvoke(1), wa.abatch([1]), bac())


outs = runasync(main())
if outs != [2, [2], [(0, 2)]]:
    fail(f"concurrent ainvoke(1), abatch([1]), abatch_as_completed([1]): expected [2, [2], [(0, 2)]], got {outs!r}")
if ca.n != 1:
    fail(f"concurrent ainvoke(1), abatch([1]) and abatch_as_completed([1]) on one wrapper: expected 1 execution, observed {ca.n}")
ok()
