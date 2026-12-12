import asyncio
import threading
import time
from lib import *

need_feature()
from langchain_core.runnables import RunnableGenerator

EXPECT = ["a", "b", "c"]

# ---------- sync stream
c = Counter()
emitted = threading.Event()
release = threading.Event()


def gen(it):
    c.hit()
    for _ in it:
        pass
    yield "a"
    yield "b"
    emitted.set()
    release.wait(15)
    yield "c"


w = RunnableGenerator(gen).with_coalesce()
ts1, r1 = run_threads([lambda: list(w.stream("in"))])           # leader
ts_early, r_early = run_threads([lambda: list(w.stream("in"))])  # joins at the very start (probably)
if not emitted.wait(15):
    cannot("underlying generator never reached its pause point")
ts2, r2 = run_threads([lambda: list(w.stream("in", {"tags": ["late"]}))])  # joins after a and b were produced
time.sleep(0.8)
release.set()
join_threads(ts1 + ts_early + ts2, r1 + r_early + r2)
for name, r in (("first", r1), ("second", r_early), ("late-joining", r2)):
    if r[0][0] != "ok":
        cannot(f"{name} stream caller raised {r[0][1]!r}")
    if r[0][1] != EXPECT:
        fail(f"stream('in') caller ({name}) received {r[0][1]!r}; every caller, including one that joined after chunks were produced, must receive all chunks {EXPECT!r} from the beginning")
if c.n != 1:
    fail(f"3 concurrent stream('in') calls ran the underlying generator {c.n} times; expected 1")
c0 = c.n
if list(w.stream("in")) != EXPECT or c.n != c0 + 1:
    fail("after the coalesced stream completed, stream('in') must run fresh (expected a new execution)")

# ---------- async astream
ca = Counter()


async def main():
    emitted = asyncio.Event()
    release = asyncio.Event()

    async def agen(it):
        ca.hit()
        async for _ in it:
            pass
        yield "a"
        yield "b"
        emitted.set()
        await release.wait()
        yield "c"

    w = RunnableGenerator(agen).with_coalesce()

    async def collect(**kw):
        return [x async for x in w.astream("in", **kw)]

    t1 = asyncio.create_task(collect())
    t2 = asyncio.create_task(collect())
    await asyncio.wait_for(emitted.wait(), 15)
    t3 = asyncio.create_task(collect())
    await asyncio.sleep(0.5)
    release.set()
    return await asyncio.gather(t1, t2, t3)


outs = runasync(main())
for o in outs:
    if o != EXPECT:
        fail(f"astream('in') caller received {o!r}; every caller, including one joining after chunks were produced, must receive all chunks {EXPECT!r} from the beginning")
if ca.n != 1:
    fail(f"3 concurrent astream('in') calls ran the underlying async generator {ca.n} times; expected 1")
ok()
