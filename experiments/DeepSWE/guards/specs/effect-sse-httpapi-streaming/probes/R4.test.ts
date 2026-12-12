import { it } from "vitest"
import { Effect, Schema, Stream } from "effect"
import { collect, Ev, mkApi, mkSse, rawText, runCase, show, Svc, SvcLive, TickA, TickB, viol, withServer } from "./zz_guard_lib.js"

it("R4", { timeout: 250000 }, async () => {
  await runCase("handle returning a Stream on an SSE endpoint is converted to an SSE response", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const got = await withServer(api, (h) => h.handle("events", () => Effect.succeed(Stream.make({ n: 1 }, { n: 2 }))),
      (client) => Effect.flatMap(client.g.events(), collect))
    if (show(got) !== show([{ n: 1 }, { n: 2 }])) viol(`handle on an SSE endpoint returning Effect.succeed(Stream of {n:1},{n:2}): client collected expected [{"n":1},{"n":2}], observed ${show(got)}`)
  })
  await runCase("handle and handleStream give the same wire bytes (struct and tagged union)", async () => {
    const U = Schema.Union(TickA, TickB)
    for (const [name, schema, items] of [
      ["struct", Ev, [{ n: 1 }, { n: 2 }, { n: 3 }]],
      ["union", U, [new TickA({ seq: 1 }), new TickB({ label: "x" }), new TickA({ seq: 2 })]]
    ] as Array<[string, any, Array<any>]>) {
      const api = mkApi(mkSse("events", "/events").addSuccess(schema))
      const a = await withServer(api, (h) => h.handleStream("events", () => Stream.fromIterable(items)), (_c, http) => rawText(http, "/events"))
      const b = await withServer(api, (h) => h.handle("events", () => Effect.succeed(Stream.fromIterable(items))), (_c, http) => rawText(http, "/events"))
      if (a.text.length === 0) viol(`handleStream (${name}) produced an empty body for 3 events`)
      if (a.text !== b.text || a.status !== b.status || a.headers["content-type"] !== b.headers["content-type"]) {
        viol(`${name} events: handle(Effect.succeed(stream)) and handleStream(stream) must produce the same SSE response; handleStream body=${JSON.stringify(a.text).slice(0, 160)} (status ${a.status}), handle body=${JSON.stringify(b.text).slice(0, 160)} (status ${b.status})`)
      }
    }
  })
  await runCase("handle: service from the handler's context is available while streaming", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const got = await withServer(api,
      (h) => h.handle("events", () => Effect.succeed(
        Stream.make(1, 2).pipe(Stream.mapEffect((n: number) => Effect.map(Svc, (s) => ({ n: n * 100 + s.label.length })))))),
      (client) => Effect.flatMap(client.g.events(), collect), [SvcLive])
    if (show(got) !== show([{ n: 103 }, { n: 203 }])) viol(`handle returning a Stream computed with a service (label 'svc'): client collected expected [{"n":103},{"n":203}], observed ${show(got)}`)
  })
})
