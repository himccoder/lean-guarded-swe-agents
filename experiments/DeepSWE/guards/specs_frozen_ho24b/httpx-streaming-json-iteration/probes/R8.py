from lib import *
need_api()
import json
cases = [("application/json", b'[1,{"a":2},3]', [1, {"a": 2}, 3]), ("application/problem+json", b'{"a":[1]}', [{"a": [1]}]),
         ("application/ndjson", b'1\n{"a":2}\n', [1, {"a": 2}]), ("application/json-seq", b'\x1e1\n\x1e{"a":2}\n', [1, {"a": 2}])]
for ct, body, exp in cases:
    for v in ["sync-mem", "async-mem"]:
        r, _ = mk(body, ct, v)
        before = (r.content, r.text, r.is_closed)
        for n in (1, 2, 3):
            kind, val = collect(r, v)
            if kind != "ok" or val != exp:
                FAILS.append(f"{v} {ct}: in-memory response iteration #{n} expected {show(exp)}, got {kind} {show(val)}")
                break
        if (r.content, r.text, r.is_closed) != before:
            FAILS.append(f"{v} {ct}: iterating changed response.content/text/is_closed of an in-memory response")
    # sync and async iteration of the same in-memory response, interleaved
    r, _ = mk(body, ct, "sync-mem")
    a = collect(r, "sync-mem"); b = collect(r, "async-mem"); c = collect(r, "sync-mem")
    if not (a == ("ok", exp) and b == ("ok", exp) and c == ("ok", exp)):
        FAILS.append(f"{ct}: in-memory response iterated sync, async, sync gave {show([a[1], b[1], c[1]])}, expected {show(exp)} each time")
    # a response whose body was read() is in memory too
    for v in ["sync-stream"]:
        r, s = mk(body, ct, v)
        r.read()
        for n in (1, 2):
            kind, val = collect(r, v)
            if kind != "ok" or val != exp:
                FAILS.append(f"{ct}: streaming response after read(): iter_json #{n} expected {show(exp)}, got {kind} {show(val)}")
                break
finish()
