"""Shared helpers for guard probes (langchain-request-coalescing)."""
import asyncio
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _exit(code):
    sys.stdout.flush()
    os._exit(code)


def fail(*lines):
    for ln in lines[:5]:
        print(ln)
    _exit(1)


def cannot(*lines):
    print("cannot evaluate (not a violation of this requirement): " + " ".join(lines))
    _exit(2)


def ok():
    _exit(0)


def need_feature():
    """Import the feature or exit 2 (R0 is the probe that reports a missing feature)."""
    try:
        from langchain_core.runnables import RunnableLambda  # noqa: F401
        from langchain_core.runnables.coalesce import InMemoryCoalesceBackend  # noqa: F401
        from langchain_core.runnables.base import Runnable
    except Exception as e:  # noqa: BLE001
        cannot(f"coalesce feature not importable: {type(e).__name__}: {e}")
    if not hasattr(Runnable, "with_coalesce"):
        cannot("Runnable.with_coalesce does not exist")


def run_threads(fns, timeout=30):
    """Run callables concurrently in threads. Returns list of ('ok', value) / ('err', exc)."""
    results = [None] * len(fns)

    def mk(i, fn):
        def run():
            try:
                results[i] = ("ok", fn())
            except BaseException as e:  # noqa: BLE001
                results[i] = ("err", e)
        return run

    ts = [threading.Thread(target=mk(i, f), daemon=True) for i, f in enumerate(fns)]
    for t in ts:
        t.start()
    return ts, results


def join_threads(ts, results, timeout=30):
    end = time.time() + timeout
    for t in ts:
        t.join(max(0.0, end - time.time()))
    if any(t.is_alive() for t in ts):
        fail("concurrent callers did not finish within %ds (possible deadlock or lost wake-up)" % timeout)
    return results


class Counter:
    def __init__(self):
        self.lock = threading.Lock()
        self.n = 0
        self.per = {}

    def hit(self, key=None):
        with self.lock:
            self.n += 1
            self.per[key] = self.per.get(key, 0) + 1


def runasync(coro, timeout=60):
    async def main():
        return await asyncio.wait_for(coro, timeout)
    try:
        return asyncio.run(main())
    except asyncio.TimeoutError:
        fail("async scenario did not finish within %ds (possible deadlock)" % timeout)
