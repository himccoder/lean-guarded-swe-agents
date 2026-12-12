import asyncio, sys, os
sys.path.insert(0, "/app")
import httpx

FAILS = []

def need_api():
    r = httpx.Response(200, headers={"content-type": "application/json"}, content=b"[]")
    if not (hasattr(r, "iter_json") and hasattr(r, "aiter_json")):
        print("setup: Response.iter_json/aiter_json missing (see R0)")
        sys.exit(2)

class SS(httpx.SyncByteStream):
    def __init__(self, chunks):
        self.chunks = chunks; self.closed = False
    def __iter__(self):
        yield from self.chunks
    def close(self):
        self.closed = True

class AS(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks = chunks; self.closed = False
    async def __aiter__(self):
        for c in self.chunks:
            yield c
    async def aclose(self):
        self.closed = True

def chunked(body, n):
    if n is None:
        return [body] if body else []
    return [body[i:i + n] for i in range(0, len(body), n)]

def mk(body, ctype, variant, chunk=None):
    """variant: sync-mem, sync-stream, async-mem, async-stream"""
    headers = {} if ctype is None else {"content-type": ctype}
    if variant.endswith("mem"):
        return httpx.Response(200, headers=headers, content=body), None
    cls = SS if variant.startswith("sync") else AS
    s = cls(chunked(body, chunk))
    return httpx.Response(200, headers=headers, stream=s), s

def collect(r, variant):
    """returns ('ok', list) or ('err', exception)"""
    try:
        if variant.startswith("sync"):
            return ("ok", list(r.iter_json()))
        async def go():
            return [x async for x in r.aiter_json()]
        return ("ok", asyncio.run(go()))
    except BaseException as e:  # noqa
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        return ("err", e)

VARIANTS = ["sync-mem", "sync-stream", "async-mem", "async-stream"]

def show(b):
    s = repr(b)
    return s if len(s) < 60 else s[:57] + "..."

def expect_values(body, ctype, expected, variants=VARIANTS, chunk=None, label=""):
    for v in variants:
        r, _ = mk(body, ctype, v, chunk)
        kind, val = collect(r, v)
        if kind == "err":
            FAILS.append(f"{label}{v}: {show(body)} as {ctype}: expected {show(expected)}, got {type(val).__name__}: {str(val)[:60]}")
        elif val != expected or [type(x) for x in val] != [type(x) for x in expected]:
            FAILS.append(f"{label}{v}: {show(body)} as {ctype}: expected {show(expected)}, got {show(val)}")

def expect_error(body, ctype, exc=Exception, variants=VARIANTS, label=""):
    for v in variants:
        r, _ = mk(body, ctype, v)
        kind, val = collect(r, v)
        if kind == "ok":
            FAILS.append(f"{label}{v}: {show(body)} as {ctype}: expected {exc.__name__}, but yielded {show(val)}")
        elif not isinstance(val, exc):
            FAILS.append(f"{label}{v}: {show(body)} as {ctype}: expected {exc.__name__}, got {type(val).__name__}: {str(val)[:60]}")

def finish(ok_msg="ok"):
    if FAILS:
        for line in FAILS[:5]:
            print(line)
        if len(FAILS) > 5:
            print(f"... and {len(FAILS) - 5} more failing cases")
        sys.exit(1)
    print(ok_msg)
    sys.exit(0)
