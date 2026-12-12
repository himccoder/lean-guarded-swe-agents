from lib import *
need_api()
cases = [("application/json", b'[1,2,3]'), ("application/vnd.x+json", b'{"a":1}'), ("application/json", b'[]'),
         ("application/ndjson", b'1\n2\n3\n'), ("application/x-ndjson", b'1\n2'),
         ("application/json-seq", b'\x1e1\n\x1e2\n'), ("application/json-seq", b'')]
for ct, body in cases:
    for v in ["sync-stream", "async-stream"]:
        for chunk in (None, 2):
            r, s = mk(body, ct, v, chunk)
            if r.is_closed:
                FAILS.append(f"{v} {ct}: response closed before iterating"); continue
            kind, val = collect(r, v)
            if kind == "err":
                FAILS.append(f"{v} {ct} {show(body)}: first iteration raised {type(val).__name__}: {str(val)[:60]}"); continue
            if not r.is_closed or not s.closed:
                FAILS.append(f"{v} {ct} {show(body)}: after full iteration expected response.is_closed True and the stream closed, got is_closed={r.is_closed}, stream.closed={s.closed}")
            kind, val = collect(r, v)
            if kind != "err" or not isinstance(val, httpx.StreamConsumed):
                FAILS.append(f"{v} {ct} {show(body)}: second iter_json iteration expected httpx.StreamConsumed, got {kind} {show(val)}")
finish()
