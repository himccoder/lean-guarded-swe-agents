import asyncio
import threading
import time
from lib import *

need_feature()
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.runnables import RunnableLambda


class H(BaseCallbackHandler):
    def __init__(self):
        self.starts = 0
        self.ends = 0

    def on_chain_start(self, *a, **k):
        self.starts += 1

    def on_chain_end(self, *a, **k):
        self.ends += 1


def report(mode, hs, runs):
    if runs != 1:
        cannot(f"{mode}: callers were not coalesced (underlying ran {runs} times), so joined-caller callbacks cannot be observed")
    for i, h in enumerate(hs):
        if h.starts < 1 or h.ends < 1:
            fail(f"{mode}: caller {i} joined an in-flight execution; its callback handler must still see chain-start and chain-end, observed starts={h.starts} ends={h.ends}")


# sync invoke
c = Counter()
gate = threading.Event()


def f(x):
    c.hit()
    gate.wait(15)
    return x


w = RunnableLambda(f).with_coalesce()
hs = [H() for _ in range(3)]
ts, res = run_threads([(lambda h=h: w.invoke(1, {"callbacks": [h]})) for h in hs])
time.sleep(1.0)
gate.set()
join_threads(ts, res)
report("invoke", hs, c.n)

# sync stream
c2 = Counter()
gate2 = threading.Event()


def f2(x):
    c2.hit()
    gate2.wait(15)
    return x


w2 = RunnableLambda(f2).with_coalesce()
hs = [H() for _ in range(3)]
ts, res = run_threads([(lambda h=h: list(w2.stream(1, {"callbacks": [h]}))) for h in hs])
time.sleep(1.0)
gate2.set()
join_threads(ts, res)
report("stream", hs, c2.n)

# batch (duplicates inside one batch)
c3 = Counter()


def f3(x):
    c3.hit()
    time.sleep(0.8)
    return x


w3 = RunnableLambda(f3).with_coalesce()
hs = [H() for _ in range(3)]
w3.batch([1, 1, 1], [{"callbacks": [h]} for h in hs])
report("batch", hs, c3.n)

# async ainvoke
c4 = Counter()


async def f4(x):
    c4.hit()
    await asyncio.sleep(0.8)
    return x


async def main():
    wa = RunnableLambda(f4).with_coalesce()
    hs = [H() for _ in range(3)]
    await asyncio.gather(*[wa.ainvoke(1, {"callbacks": [h]}) for h in hs])
    return hs


hs = runasync(main())
report("ainvoke", hs, c4.n)
ok()
