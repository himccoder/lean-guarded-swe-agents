import asyncio, sys
import httpx

def need():
    """exit 2 if the feature entry points are missing (R0 reports that)."""
    if not (hasattr(httpx.Response, "iter_multipart") and hasattr(httpx.Response, "aiter_multipart")
            and hasattr(httpx, "MultipartPart")):
        print("feature entry points missing (iter_multipart/aiter_multipart/MultipartPart)")
        sys.exit(2)

def hdrs(ct, extra=()):
    h = []
    if ct is not None:
        h.append((b"content-type", ct if isinstance(ct, bytes) else ct.encode("ascii")))
    h.extend(extra)
    return h

def split(body, n):
    if n is None:
        return [body]
    return [body[i:i + n] for i in range(0, len(body), n)] or [b""]

def make(ct, body, mode="mem", chunk=None, aio=False):
    """mode 'mem' = in-memory body; 'stream' = streaming iterator body."""
    h = hdrs(ct)
    try:
        if mode == "mem":
            return httpx.Response(200, headers=h, content=body)
        chunks = split(body, chunk)
        if aio:
            async def g():
                for c in chunks:
                    yield c
            return httpx.Response(200, headers=h, content=g())
        return httpx.Response(200, headers=h, content=iter(chunks))
    except Exception as e:
        print("could not build response: %r" % (e,))
        sys.exit(2)

def run_sync(ct, body, mode="mem", chunk=None):
    r = make(ct, body, mode, chunk)
    try:
        return ("ok", list(r.iter_multipart()))
    except Exception as e:
        return ("err", e)

def run_async(ct, body, mode="mem", chunk=None):
    r = make(ct, body, mode, chunk, aio=True)
    async def go():
        return [p async for p in r.aiter_multipart()]
    try:
        return ("ok", asyncio.run(go()))
    except Exception as e:
        return ("err", e)

def runs(ct, body, chunk=None):
    """yield (label, result) for sync and async, memory and streaming."""
    out = []
    out.append(("sync/mem", run_sync(ct, body)))
    out.append(("sync/stream", run_sync(ct, body, "stream", chunk)))
    out.append(("async/mem", run_async(ct, body)))
    out.append(("async/stream", run_async(ct, body, "stream", chunk)))
    return out

def simp(parts):
    return [(list(p.headers.multi_items()), p.content) for p in parts]

def fail(msg):
    print(msg)
    sys.exit(1)

def expect_parts(label, ct, body, expected_contents, chunk=None):
    for lab, (k, v) in runs(ct, body, chunk):
        if k == "err":
            fail("%s [%s]: Content-Type %r body %r: expected parts %r, got %s: %s" % (label, lab, ct, body[:80], expected_contents, type(v).__name__, v))
        got = [p.content for p in v]
        if got != expected_contents:
            fail("%s [%s]: Content-Type %r body %r: expected part contents %r, got %r" % (label, lab, ct, body[:80], expected_contents, got))

def expect_err(label, ct, body, chunk=None, modes=None):
    for lab, (k, v) in runs(ct, body, chunk):
        if k == "ok":
            fail("%s [%s]: Content-Type %r body %r: expected httpx.DecodingError, got parts %r" % (label, lab, ct, body[:80], [p.content for p in v]))
        if not isinstance(v, httpx.DecodingError):
            fail("%s [%s]: Content-Type %r body %r: expected httpx.DecodingError, got %s: %s" % (label, lab, ct, body[:80], type(v).__name__, v))
