import asyncio
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda

INPUTS = [1, 2, 1, 3, 2, 1]
EXPECT = [x * 10 for x in INPUTS]
UNIQUE = len(set(INPUTS))
CONFIGS = [{"tags": [f"t{i}"]} for i in range(len(INPUTS))]

c = Counter()


def f(x):
    c.hit(x)
    time.sleep(0.8)
    return x * 10


w = RunnableLambda(f).with_coalesce()
out = w.batch(INPUTS, CONFIGS)
if out != EXPECT:
    fail(f"batch({INPUTS}) must preserve positional order: expected {EXPECT}, got {out!r}")
if c.n != UNIQUE or any(v != 1 for v in c.per.values()):
    fail(f"batch({INPUTS}) must coalesce duplicates per item: expected {UNIQUE} executions (one per distinct input), observed {c.n} {dict(c.per)}")
c0 = c.n
if w.batch([1, 1]) != [10, 10] or c.n != c0 + 1:
    fail("a second batch([1, 1]) after completion must run fresh once for input 1 (expected exactly 1 new execution)")

ca = Counter()


async def af(x):
    ca.hit(x)
    await asyncio.sleep(0.8)
    return x * 10


wa = RunnableLambda(af).with_coalesce()
aout = runasync(wa.abatch(INPUTS, CONFIGS))
if aout != EXPECT:
    fail(f"abatch({INPUTS}) must preserve positional order: expected {EXPECT}, got {aout!r}")
if ca.n != UNIQUE or any(v != 1 for v in ca.per.values()):
    fail(f"abatch({INPUTS}) must coalesce duplicates per item: expected {UNIQUE} executions, observed {ca.n} {dict(ca.per)}")
ok()
