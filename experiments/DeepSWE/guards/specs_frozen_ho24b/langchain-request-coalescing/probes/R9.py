import asyncio
import threading
from lib import *

need_feature()
from langchain_core.runnables.coalesce import CoalesceBackend, CoalesceStats, InMemoryCoalesceBackend

if not issubclass(InMemoryCoalesceBackend, CoalesceBackend):
    fail("InMemoryCoalesceBackend must implement/subclass CoalesceBackend")
b = InMemoryCoalesceBackend()
s = b.stats
if not isinstance(s, CoalesceStats) or (s.active, s.coalesced, s.total) != (0, 0, 0):
    fail(f"a new InMemoryCoalesceBackend().stats should be CoalesceStats(active=0, coalesced=0, total=0); got {s!r}")
if b.is_active("k"):
    fail("is_active('k') must be False before anything was registered")
first = b.register("k")
if not isinstance(first, bool):
    fail(f"register(key) must return a bool; got {first!r}")
if not b.is_active("k") or b.stats.active != 1:
    fail(f"after register('k'): is_active('k') must be True and stats.active 1; got {b.is_active('k')}, {b.stats.active}")
b.complete("k", result=1)
if b.is_active("k") or b.stats.active != 0:
    fail(f"after complete('k', result=1): is_active('k') must be False and stats.active 0; got {b.is_active('k')}, {b.stats.active}")
b.register("e")
b.complete("e", error=ValueError("x"))
if b.is_active("e"):
    fail("after complete('e', error=...): is_active('e') must be False")

# async counterparts
async def amain():
    ab = InMemoryCoalesceBackend()
    if await ab.ais_active("k"):
        return "ais_active('k') must be False before registering"
    r = await ab.aregister("k")
    if not isinstance(r, bool):
        return f"aregister must return a bool; got {r!r}"
    if not await ab.ais_active("k"):
        return "after aregister('k'), ais_active('k') must be True"
    await ab.acomplete("k", result=2)
    if await ab.ais_active("k"):
        return "after acomplete('k', result=2), ais_active('k') must be False"
    return None


msg = runasync(amain())
if msg:
    fail(msg)

# thread safety: concurrent register of the same key -> exactly one caller differs from the rest
N = 24
b = InMemoryCoalesceBackend()
barrier = threading.Barrier(N)


def reg():
    barrier.wait(10)
    return b.register("same")


ts, res = run_threads([reg] * N)
join_threads(ts, res)
vals = [r[1] for r in res if r[0] == "ok"]
if len(vals) != N:
    fail(f"concurrent register('same') from {N} threads raised: {[r[1] for r in res if r[0] == 'err'][:1]!r}")
t = sum(1 for v in vals if v)
if t not in (1, N - 1):
    fail(f"{N} threads registering the same key concurrently: exactly one caller must be distinguished from the others (one True and {N-1} False, or the inverse); observed {t} True results")
if b.stats.active != 1:
    fail(f"after {N} concurrent register('same'), stats.active must be 1; got {b.stats.active}")

# distinct keys concurrently, then complete concurrently
b = InMemoryCoalesceBackend()
barrier = threading.Barrier(N)


def regd(i):
    def run():
        barrier.wait(10)
        for j in range(50):
            b.register(f"k{i}-{j}")
    return run


ts, res = run_threads([regd(i) for i in range(N)])
join_threads(ts, res)
if b.stats.active != N * 50:
    fail(f"after registering {N*50} distinct keys from {N} threads, stats.active must be {N*50}; got {b.stats.active} (lost updates under concurrency)")
barrier2 = threading.Barrier(N)


def compd(i):
    def run():
        barrier2.wait(10)
        for j in range(50):
            b.complete(f"k{i}-{j}", result=j)
    return run


ts, res = run_threads([compd(i) for i in range(N)])
join_threads(ts, res)
if b.stats.active != 0:
    fail(f"after completing all keys, stats.active must be 0; got {b.stats.active}")
ok()
