import asyncio
from lib import fail, ok

try:
    from langchain_core.runnables import RunnableLambda
    from langchain_core.runnables.base import Runnable
    from langchain_core.runnables.coalesce import (
        CoalesceBackend,
        CoalesceStats,
        InMemoryCoalesceBackend,
    )
except Exception as e:  # noqa: BLE001
    fail("importing CoalesceBackend, CoalesceStats, InMemoryCoalesceBackend from "
         f"langchain_core.runnables.coalesce failed: {type(e).__name__}: {e}")

if not hasattr(Runnable, "with_coalesce"):
    fail("Runnable has no with_coalesce method")

try:
    r = RunnableLambda(lambda x: x + 1)
    w = r.with_coalesce()
    got = w.invoke(1)
    if got != 2:
        fail(f"RunnableLambda(lambda x: x+1).with_coalesce().invoke(1): expected 2, got {got!r}")
    w2 = r.with_coalesce(backend=InMemoryCoalesceBackend())
    if w2.invoke(5) != 6:
        fail("with_coalesce(backend=InMemoryCoalesceBackend()).invoke(5): expected 6")
    if w.batch([1, 2]) != [2, 3]:
        fail(f"with_coalesce().batch([1, 2]): expected [2, 3], got {w.batch([1, 2])!r}")
    if list(w.stream(1)) != [2]:
        fail(f"with_coalesce().stream(1): expected [2], got {list(w.stream(1))!r}")
    if asyncio.run(w.ainvoke(1)) != 2:
        fail("with_coalesce().ainvoke(1): expected 2")
    info = w.coalesce_info()
    for f in ("active", "coalesced", "total"):
        if not hasattr(info, f):
            fail(f"coalesce_info() result has no attribute {f!r}: {info!r}")
    w.coalesce_clear()
except SystemExit:
    raise
except Exception as e:  # noqa: BLE001
    fail(f"simplest with_coalesce() usage crashed: {type(e).__name__}: {e}")

import langchain_core.runnables as rr
for n in ("CoalesceBackend", "CoalesceStats", "InMemoryCoalesceBackend"):
    if n not in rr.__all__ or not hasattr(rr, n):
        fail(f"{n} is not exported from langchain_core.runnables")
ok()
