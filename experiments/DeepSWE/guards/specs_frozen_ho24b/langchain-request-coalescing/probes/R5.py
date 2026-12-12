import asyncio
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda

INPUTS = [1, 2, 1, 3, 2, 1]
DELAY = {1: 0.9, 2: 0.3, 3: 0.6}


def check(order, name, runs):
    seen = {}
    for i, o in order:
        if o != INPUTS[i] * 10:
            fail(f"{name}({INPUTS}): item {i} should yield {INPUTS[i] * 10}, got {o!r}")
        seen[i] = o
    if sorted(seen) != list(range(len(INPUTS))) or len(order) != len(INPUTS):
        fail(f"{name}({INPUTS}) must yield every index exactly once; got {[i for i, _ in order]}")
    idx = [i for i, _ in order]
    for val in set(INPUTS):
        pos = sorted(idx.index(i) for i, v in enumerate(INPUTS) if v == val)
        if pos[-1] - pos[0] != len(pos) - 1:
            fail(f"{name}({INPUTS}): coalesced duplicates of input {val} must be yielded consecutively; yielded index order was {idx}")
    if runs != len(set(INPUTS)):
        fail(f"{name}({INPUTS}): expected {len(set(INPUTS))} executions (duplicates coalesced), observed {runs}")


c = Counter()


def f(x):
    c.hit(x)
    time.sleep(DELAY[x])
    return x * 10


w = RunnableLambda(f).with_coalesce()
check(list(w.batch_as_completed(INPUTS)), "batch_as_completed", c.n)

ca = Counter()


async def af(x):
    ca.hit(x)
    await asyncio.sleep(DELAY[x])
    return x * 10


wa = RunnableLambda(af).with_coalesce()


async def main():
    return [p async for p in wa.abatch_as_completed(INPUTS)]


check(runasync(main()), "abatch_as_completed", ca.n)
ok()
