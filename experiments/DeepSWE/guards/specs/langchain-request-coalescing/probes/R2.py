import asyncio
import threading
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda


def sync_case(name, calls, expect_runs):
    c = Counter()
    gate = threading.Event()

    def f(x, **kw):
        c.hit()
        gate.wait(15)
        return "done"

    w = RunnableLambda(f).with_coalesce()
    ts, res = run_threads([(lambda call=call: call(w)) for call in calls])
    time.sleep(1.0)
    gate.set()
    join_threads(ts, res)
    errs = [r[1] for r in res if r[0] == "err"]
    if errs:
        cannot(f"case {name}: call raised {type(errs[0]).__name__}: {errs[0]}")
    if c.n != expect_runs:
        fail(f"case {name}: expected the underlying runnable to run {expect_runs} time(s) for these concurrent calls; it ran {c.n}")


sync_case("config differs",
          [lambda w: w.invoke({"q": 1}, {"tags": ["a"]}),
           lambda w: w.invoke({"q": 1}, {"tags": ["b"], "metadata": {"m": 1}}),
           lambda w: w.invoke({"q": 1})], 1)
sync_case("kwargs differ",
          [lambda w: w.invoke(5, mode="a"), lambda w: w.invoke(5, mode="b"), lambda w: w.invoke(5)], 1)
sync_case("dict key order differs",
          [lambda w: w.invoke({"a": 1, "b": [1, 2], "c": "x"}),
           lambda w: w.invoke({"c": "x", "b": [1, 2], "a": 1}),
           lambda w: w.invoke({"b": [1, 2], "c": "x", "a": 1})], 1)
sync_case("dict order + config together",
          [lambda w: w.invoke({"a": 1, "b": 2}, {"tags": ["t"]}),
           lambda w: w.invoke({"b": 2, "a": 1}, {"metadata": {"k": "v"}})], 1)
sync_case("different inputs are not coalesced",
          [lambda w: w.invoke(1), lambda w: w.invoke(2), lambda w: w.invoke({"a": 1}), lambda w: w.invoke({"a": 2})], 4)

# async path
ca = Counter()


async def af(x, **kw):
    ca.hit()
    await asyncio.sleep(0.8)
    return "done"


async def main():
    w = RunnableLambda(af).with_coalesce()
    await asyncio.gather(w.ainvoke({"a": 1, "b": 2}, {"tags": ["x"]}),
                         w.ainvoke({"b": 2, "a": 1}, {"tags": ["y"]}),
                         w.ainvoke({"a": 1, "b": 2}, mode="z"))
    n1 = ca.n
    w2 = RunnableLambda(af).with_coalesce()
    await asyncio.gather(w2.ainvoke(1), w2.ainvoke(2))
    return n1, ca.n - n1


n1, n2 = runasync(main())
if n1 != 1:
    fail(f"async: ainvoke with the same dict input in different key order, config or kwargs ran the function {n1} times; expected 1")
if n2 != 2:
    fail(f"async: ainvoke(1) and ainvoke(2) concurrently ran the function {n2} times; different inputs must not be coalesced (expected 2)")
ok()
