"""Probes for existing behaviour that must survive the change.

Usage: python preserve.py <RID>
"""

import asyncio
import json
import sys

from incr_lib import KIND_LABEL, ProbeError, Violation, main_guard, make_transport, short, start_ws

TIMEOUT = 60


def _run(coro):
    try:
        return asyncio.run(asyncio.wait_for(coro, TIMEOUT))
    except asyncio.TimeoutError:
        raise Violation(f"timed out after {TIMEOUT}s")


# R23: an empty payload {} is still a protocol error for session.execute
def r23():
    from gql import Client, gql
    from gql.transport.exceptions import TransportProtocolError

    fails = []
    for kind, sub, mtype in (
        ("ws", "graphql-transport-ws", "next"),
        ("ws_apollo", "graphql-ws", "data"),
    ):
        async def go():
            try:
                url, stop = await start_ws(
                    None, sub, raw_messages=[json.dumps({"type": mtype, "id": "QID", "payload": {}}).replace("QID", "{qid}")]
                )
            except Exception as e:
                raise ProbeError(f"ws server: {e!r}")
            outcome = None
            try:
                transport = make_transport(kind, url)
                try:
                    async with Client(transport=transport) as session:
                        try:
                            res = await session.execute(gql("query { hello }"))
                            outcome = f"returned {short(res)}"
                        except TransportProtocolError:
                            outcome = "ok"
                        except Exception as e:
                            outcome = f"raised {type(e).__name__}: {str(e)[:120]}"
                except TransportProtocolError:
                    outcome = outcome or "ok"
            finally:
                await stop()
            return outcome

        try:
            outcome = _run(go())
        except Violation as v:
            outcome = str(v)
        if outcome != "ok":
            fails.append(
                f"[{KIND_LABEL[kind]}] session.execute on a '{mtype}' message whose payload "
                f"is {{}} (no data/errors/incremental/hasNext) {outcome}; expected "
                "TransportProtocolError as before"
            )
    return fails


# R24: websocket subscriptions still yield each payload's own data (no merging)
def r24():
    from gql import Client, gql

    payloads = [{"data": {"count": 1, "a": 1}}, {"data": {"count": 2}}, {"data": {"count": 3}}]
    want = [p["data"] for p in payloads]
    fails = []
    for kind, sub in (("ws", "graphql-transport-ws"), ("ws_apollo", "graphql-ws")):
        async def go():
            try:
                url, stop = await start_ws(payloads, sub)
            except Exception as e:
                raise ProbeError(f"ws server: {e!r}")
            got = []
            try:
                transport = make_transport(kind, url)
                async with Client(transport=transport) as session:
                    async for r in session.subscribe(gql("subscription { count }")):
                        got.append(r)
            except Exception as e:
                return f"raised {type(e).__name__}: {str(e)[:120]} after {short(got)}"
            finally:
                await stop()
            return got

        try:
            got = _run(go())
        except Violation as v:
            got = str(v)
        if got != want:
            fails.append(
                f"[{KIND_LABEL[kind]}] session.subscribe over 3 'next/data' payloads gave "
                f"{short(got)}; expected each payload's own data {short(want)}"
            )
    return fails


# R25: HTTP multipart subscriptions (subscriptionSpec=1.0) keep working
def r25():
    from aiohttp import web
    from gql import Client, gql
    from gql.transport.aiohttp import AIOHTTPTransport

    books = [{"title": "Book 1"}, {"title": "Book 2"}]
    record = {}

    async def go():
        async def handler(request):
            record["accept"] = request.headers.get("Accept", "")
            resp = web.StreamResponse()
            resp.headers["Content-Type"] = (
                "multipart/mixed;boundary=graphql;subscriptionSpec=1.0,application/json"
            )
            resp.enable_chunked_encoding()
            await resp.prepare(request)
            for b in books:
                await resp.write(
                    (
                        "--graphql\r\nContent-Type: application/json\r\n\r\n"
                        + json.dumps({"payload": {"data": {"book": b}}})
                        + "\r\n"
                    ).encode()
                )
                await asyncio.sleep(0)
            await resp.write(b"--graphql--\r\n")
            await resp.write_eof()
            return resp

        try:
            app = web.Application()
            app.router.add_route("POST", "/", handler)
            runner = web.AppRunner(app)
            await runner.setup()
            site = web.TCPSite(runner, "127.0.0.1", 0)
            await site.start()
            port = site._server.sockets[0].getsockname()[1]
        except Exception as e:
            raise ProbeError(f"http server: {e!r}")
        got = []
        try:
            async with Client(transport=AIOHTTPTransport(url=f"http://127.0.0.1:{port}/")) as s:
                async for r in s.subscribe(gql("subscription { book { title } }")):
                    got.append(r)
        except Exception as e:
            return f"raised {type(e).__name__}: {str(e)[:120]} after {short(got)}"
        finally:
            await runner.cleanup()
        return got

    want = [{"book": b} for b in books]
    try:
        got = _run(go())
    except Violation as v:
        got = str(v)
    fails = []
    if got != want:
        fails.append(
            f"AIOHTTPTransport multipart subscription (subscriptionSpec=1.0, payload-wrapped "
            f"parts) gave {short(got)}; expected {short(want)}"
        )
    acc = record.get("accept", "")
    if "subscriptionSpec=1.0" not in acc:
        fails.append(
            f"session.subscribe over AIOHTTPTransport sent Accept {acc!r}; expected it to "
            "still contain 'subscriptionSpec=1.0'"
        )
    return fails


SCEN = {"R23": r23, "R24": r24, "R25": r25}

if __name__ == "__main__":
    main_guard(SCEN[sys.argv[1]])
