"""Shared helpers for the incremental-delivery probes.

Runs a scripted server (HTTP multipart or WebSocket) that emits a fixed list of
GraphQL incremental-delivery payloads, drives `session.execute_incremental(query)`
against it through a real gql transport, and snapshots every yielded result at
the moment it is yielded.

Exit codes: 0 holds, 1 violated, 2 could not evaluate.
"""

import asyncio
import copy
import json
import sys
import traceback

HTTP_CT = "multipart/mixed;boundary=graphql;deferSpec=20220824"
RUN_TIMEOUT = 60

KIND_LABEL = {
    "http": "HTTP multipart (AIOHTTPTransport)",
    "ws": "WebSocket graphql-transport-ws (WebsocketsTransport)",
    "ws_apollo": "WebSocket apollo graphql-ws subprotocol (WebsocketsTransport)",
    "aiohttp_ws": "WebSocket graphql-transport-ws (AIOHTTPWebsocketsTransport)",
}


class Violation(Exception):
    pass


class ProbeError(Exception):
    pass


def short(obj, n=260):
    try:
        s = json.dumps(obj, sort_keys=True, default=repr)
    except Exception:
        s = repr(obj)
    return s if len(s) <= n else s[: n - 3] + "..."


def error_messages(errors):
    if not errors:
        return []
    out = []
    try:
        for e in errors:
            if isinstance(e, dict):
                out.append(str(e.get("message", e)))
            elif hasattr(e, "message"):
                out.append(str(e.message))
            else:
                out.append(str(e))
    except TypeError:
        out.append(str(errors))
    return out


def snapshot(r):
    missing = [
        a for a in ("data", "has_next", "errors", "extensions") if not hasattr(r, a)
    ]
    if missing:
        raise Violation(
            f"execute_incremental yielded a {type(r).__name__} without attribute(s) "
            f"{', '.join('.' + m for m in missing)}"
        )
    try:
        data = copy.deepcopy(r.data)
    except Exception:
        data = r.data
    try:
        ext = copy.deepcopy(r.extensions)
    except Exception:
        ext = r.extensions
    return {
        "data": data,
        "has_next": r.has_next,
        "errors": r.errors,
        "error_messages": error_messages(r.errors),
        "extensions": ext,
    }


# ---------------------------------------------------------------- servers


async def start_http(payloads=None, json_body=None, record=None, content_type=HTTP_CT):
    from aiohttp import web

    async def handler(request):
        if record is not None:
            record["headers"] = dict(request.headers)
            record["body"] = await request.text()
        if json_body is not None:
            return web.Response(
                text=json.dumps(json_body), content_type="application/json"
            )
        resp = web.StreamResponse()
        resp.headers["Content-Type"] = content_type
        resp.enable_chunked_encoding()
        await resp.prepare(request)
        for p in payloads:
            part = (
                "--graphql\r\n"
                "Content-Type: application/json\r\n"
                "\r\n"
                f"{json.dumps(p)}\r\n"
            )
            await resp.write(part.encode())
            await asyncio.sleep(0)
        await resp.write(b"--graphql--\r\n")
        await resp.write_eof()
        return resp

    app = web.Application()
    app.router.add_route("POST", "/", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]

    async def stop():
        await runner.cleanup()

    return f"http://127.0.0.1:{port}/", stop


async def start_ws(payloads, subprotocol, raw_messages=None):
    """subprotocol: 'graphql-transport-ws' (next messages) or 'graphql-ws' (apollo,
    data messages). raw_messages: optional list of raw strings to send instead of
    the payload messages (each may contain {qid})."""
    import websockets

    data_type = "next" if subprotocol == "graphql-transport-ws" else "data"

    async def handler(ws):
        try:
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                except Exception:
                    continue
                t = msg.get("type")
                if t == "connection_init":
                    await ws.send(json.dumps({"type": "connection_ack"}))
                elif t in ("subscribe", "start"):
                    qid = msg.get("id")
                    if raw_messages is not None:
                        for m in raw_messages:
                            await ws.send(m.replace("{qid}", str(qid)))
                    else:
                        for p in payloads:
                            await ws.send(
                                json.dumps({"type": data_type, "id": qid, "payload": p})
                            )
                    await ws.send(
                        json.dumps({"type": "complete", "id": qid, "payload": None})
                    )
                elif t == "ping":
                    await ws.send(json.dumps({"type": "pong"}))
                elif t == "connection_terminate":
                    await ws.close()
                    return
        except websockets.exceptions.ConnectionClosed:
            pass

    server = await websockets.serve(
        handler, "127.0.0.1", 0, subprotocols=[subprotocol]
    )
    port = server.sockets[0].getsockname()[1]

    async def stop():
        server.close()
        try:
            await asyncio.wait_for(server.wait_closed(), timeout=5)
        except Exception:
            pass

    return f"ws://127.0.0.1:{port}/graphql", stop


async def start_server(kind, payloads=None, json_body=None, record=None):
    try:
        if kind == "http":
            return await start_http(payloads, json_body=json_body, record=record)
        if kind in ("ws", "aiohttp_ws"):
            return await start_ws(payloads, "graphql-transport-ws")
        if kind == "ws_apollo":
            return await start_ws(payloads, "graphql-ws")
    except Exception as e:  # our own server could not start
        raise ProbeError(f"could not start test server for {kind}: {e!r}")
    raise ProbeError(f"unknown kind {kind}")


def make_transport(kind, url):
    try:
        if kind == "http":
            from gql.transport.aiohttp import AIOHTTPTransport

            return AIOHTTPTransport(url=url)
        if kind == "ws":
            from gql.transport.websockets import WebsocketsTransport

            return WebsocketsTransport(
                url=url, subprotocols=[WebsocketsTransport.GRAPHQLWS_SUBPROTOCOL]
            )
        if kind == "ws_apollo":
            from gql.transport.websockets import WebsocketsTransport

            return WebsocketsTransport(
                url=url, subprotocols=[WebsocketsTransport.APOLLO_SUBPROTOCOL]
            )
        if kind == "aiohttp_ws":
            from gql.transport.aiohttp_websockets import AIOHTTPWebsocketsTransport

            return AIOHTTPWebsocketsTransport(
                url=url,
                subprotocols=[AIOHTTPWebsocketsTransport.GRAPHQLWS_SUBPROTOCOL],
            )
    except ImportError as e:
        raise Violation(f"cannot import the {KIND_LABEL[kind]} transport: {e}")
    raise ProbeError(f"unknown kind {kind}")


# ---------------------------------------------------------------- client side


async def _collect(kind, query, payloads, json_body, record, max_results):
    from gql import Client, gql

    url, stop = await start_server(kind, payloads, json_body=json_body, record=record)
    snaps = []
    stage = "connecting the client"
    try:
        transport = make_transport(kind, url)
        async with Client(transport=transport) as session:
            stage = "calling execute_incremental"
            if not hasattr(session, "execute_incremental"):
                raise Violation(
                    f"{type(session).__name__} has no method execute_incremental"
                )
            gen = session.execute_incremental(gql(query))
            if not hasattr(gen, "__aiter__"):
                if asyncio.iscoroutine(gen):
                    gen.close()
                raise Violation(
                    "session.execute_incremental(query) must return an async "
                    f"generator usable with 'async for'; got {type(gen).__name__}"
                )
            stage = "iterating execute_incremental"
            async for r in gen:
                snaps.append(snapshot(r))
                if len(snaps) >= max_results:
                    break
            stage = "closing the client"
    except Violation:
        raise
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)
        where = f" at {tb[-1].filename}:{tb[-1].lineno}" if tb else ""
        raise Violation(
            f"[{KIND_LABEL[kind]}] {type(e).__name__} while {stage}{where}: "
            f"{str(e)[:200]} (after {len(snaps)} yielded result(s))"
        )
    finally:
        await stop()
    return snaps


def run(kind, query, payloads=None, json_body=None, record=None, max_results=50):
    """Returns the list of snapshots; raises Violation/ProbeError."""

    async def main():
        try:
            return await asyncio.wait_for(
                _collect(kind, query, payloads, json_body, record, max_results),
                RUN_TIMEOUT,
            )
        except asyncio.TimeoutError:
            raise Violation(
                f"[{KIND_LABEL[kind]}] execute_incremental did not finish within "
                f"{RUN_TIMEOUT}s for a server that sent {len(payloads or [])} "
                "payload(s) and then completed"
            )

    return asyncio.run(main())


# ---------------------------------------------------------------- checks


def expect_sequence(kind, snaps, expected, check_has_next=True):
    """expected: list of (data, has_next). Returns list of failure strings."""
    label = KIND_LABEL[kind]
    fails = []
    if len(snaps) != len(expected):
        fails.append(
            f"[{label}] expected {len(expected)} yielded results (one per payload), "
            f"got {len(snaps)}; .data of yielded results: "
            f"{short([s['data'] for s in snaps])}"
        )
    for i, (s, (data, hn)) in enumerate(zip(snaps, expected), start=1):
        if s["data"] != data:
            fails.append(
                f"[{label}] result #{i} .data = {short(s['data'])}; expected the "
                f"accumulated {short(data)}"
            )
        if check_has_next and bool(s["has_next"]) != hn:
            fails.append(
                f"[{label}] result #{i} .has_next = {s['has_next']!r}; expected {hn} "
                "(the payload's hasNext)"
            )
    return fails


def finish(fails, ok_msg="ok"):
    if fails:
        for f in fails[:5]:
            print(f)
        sys.exit(1)
    print(ok_msg)
    sys.exit(0)


def main_guard(fn):
    """Run fn() -> list of failures, mapping exceptions to exit codes."""
    try:
        fails = fn()
    except Violation as v:
        print(str(v)[:600])
        sys.exit(1)
    except ProbeError as p:
        print(f"probe could not evaluate: {p}")
        sys.exit(2)
    except SystemExit:
        raise
    except Exception:
        print("probe internal error:")
        traceback.print_exc(limit=3, file=sys.stdout)
        sys.exit(2)
    finish(fails)


def run_scenario_all(kinds, query, payloads, expected):
    fails = []
    for kind in kinds:
        try:
            snaps = run(kind, query, payloads)
        except Violation as v:
            fails.append(str(v))
            continue
        fails.extend(expect_sequence(kind, snaps, expected))
    return fails
