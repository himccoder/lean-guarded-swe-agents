import { it } from "vitest"
import { Effect, Stream } from "effect"
import { collect, Ev, Mw, MwLive, mkApi, mkSse, runCase, show, Svc, SvcLive, viol, Who, withServer } from "./zz_guard_lib.js"

it("R3", { timeout: 250000 }, async () => {
  const expectEq = (what: string, expected: unknown, got: unknown) => {
    if (show(expected) !== show(got)) viol(`${what}: expected ${show(expected)}, observed ${show(got)}`)
  }
  await runCase("handleStream: stream becomes typed client stream, in order", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const got = await withServer(api, (h) => h.handleStream("events", () => Stream.make({ n: 10 }, { n: 20 }, { n: 30 }, { n: 40 })),
      (client) => Effect.flatMap(client.g.events(), collect))
    expectEq("handleStream emitting 4 events {n:10},{n:20},{n:30},{n:40}; client collected", [{ n: 10 }, { n: 20 }, { n: 30 }, { n: 40 }], got)
  })
  await runCase("handleStream: single-event and empty streams", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const one = await withServer(api, (h) => h.handleStream("events", () => Stream.make({ n: 7 })), (client) => Effect.flatMap(client.g.events(), collect))
    expectEq("handleStream emitting a single event {n:7}; client collected", [{ n: 7 }], one)
    const none = await withServer(api, (h) => h.handleStream("events", () => Stream.empty), (client) => Effect.flatMap(client.g.events(), collect))
    expectEq("handleStream emitting an empty stream; client collected", [], none)
  })
  await runCase("handleStream: service from the handler's context is available while streaming", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const got = await withServer(api,
      (h) => h.handleStream("events", () =>
        Stream.make(1, 2, 3).pipe(Stream.mapEffect((n: number) => Effect.map(Svc, (s) => ({ n: n * 100 + s.label.length }))))),
      (client) => Effect.flatMap(client.g.events(), collect), [SvcLive])
    expectEq("stream whose elements are computed with a service (label 'svc', length 3) provided by the handler layer", [{ n: 103 }, { n: 203 }, { n: 303 }], got)
  })
  await runCase("handleStream: service provided by endpoint middleware is available while streaming", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev).middleware(Mw))
    const got = await withServer(api,
      (h) => h.handleStream("events", () =>
        Stream.make(1, 2).pipe(Stream.mapEffect((n: number) => Effect.map(Who, (w) => ({ n: n + w.name.length }))))),
      (client) => Effect.flatMap(client.g.events(), collect), [MwLive])
    expectEq("stream using a service provided by middleware (name 'mw', length 2)", [{ n: 3 }, { n: 4 }], got)
  })
})
