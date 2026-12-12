import { HttpApiClient, HttpApiSchema, HttpClient } from "@effect/platform"
import { it } from "vitest"
import { Effect, Either, Schema, Stream } from "effect"
import { isStream, collect, Ev, mkApi, mkSse, runCase, show, viol, withServer } from "./zz_guard_lib.js"

class NotFoundErr extends Schema.TaggedClass<NotFoundErr>()("NotFoundErr", {}, HttpApiSchema.annotations({ status: 404 })) {}

it("R12", { timeout: 280000 }, async () => {
  await runCase("client returns a Stream for SSE endpoints (make, group, endpoint)", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const r: any = await withServer(api, (h) => h.handleStream("events", () => Stream.make({ n: 1 }, { n: 2 })),
      (client, http) => Effect.gen(function*() {
        const viaMake = yield* client.g.events()
        const g: any = yield* HttpApiClient.group(api as any, { group: "g", httpClient: http } as any)
        const viaGroup = yield* g.events()
        const e: any = yield* HttpApiClient.endpoint(api as any, { group: "g", endpoint: "events", httpClient: http } as any)
        const viaEndpoint = yield* e()
        return {
          isStream: [viaMake, viaGroup, viaEndpoint].map((s) => isStream(s)),
          vals: [yield* collect(viaMake), yield* collect(viaGroup), yield* collect(viaEndpoint)]
        }
      }))
    const names = ["HttpApiClient.make", "HttpApiClient.group", "HttpApiClient.endpoint"]
    r.isStream.forEach((ok: boolean, i: number) => { if (!ok) viol(`${names[i]} client call to an SSE endpoint expected to succeed with a Stream, observed a non-Stream value`) })
    r.vals.forEach((v: unknown, i: number) => { if (show(v) !== show([{ n: 1 }, { n: 2 }])) viol(`${names[i]} client stream expected [{"n":1},{"n":2}], observed ${show(v)}`) })
  })
  await runCase("declared error response fails the outer Effect (before any streaming)", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev).addError(NotFoundErr))
    const r: any = await withServer(api, (h) => h.handle("events", () => Effect.fail(new NotFoundErr())),
      (client) => Effect.either(client.g.events()))
    if (!Either.isLeft(r) || !(r.left instanceof NotFoundErr)) viol(`SSE endpoint whose handler fails with a declared 404 NotFoundErr: client call expected to fail with NotFoundErr, observed ${show(Either.isLeft(r) ? { left: r.left } : { right: "a successful value (stream)" })}`)
  })
  await runCase("undeclared error status (server defect, 500) fails the outer Effect", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const r: any = await withServer(api, (h) => h.handle("events", () => Effect.die("boom")),
      (client) => Effect.either(client.g.events()))
    if (!Either.isLeft(r)) viol("SSE endpoint whose handler dies (HTTP 500): client call expected to fail, observed success with a value (stream)")
  })
})
