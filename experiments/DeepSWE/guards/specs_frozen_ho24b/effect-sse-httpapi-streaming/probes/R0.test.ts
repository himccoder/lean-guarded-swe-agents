import { HttpApiEndpoint } from "@effect/platform"
import { it } from "vitest"
import { Effect, Schema, Stream } from "effect"
import { collect, Ev, loadSSE, mkApi, mkSse, runCase, show, viol, withServer } from "./zz_guard_lib.js"

it("R0", { timeout: 200000 }, async () => {
  await runCase("R0 smoke: SSE endpoint streams typed events end to end", async () => {
    if (typeof (HttpApiEndpoint as any).sse !== "function") viol("HttpApiEndpoint.sse is not exported / not a function")
    if (typeof (HttpApiEndpoint as any).isSSE !== "function") viol("HttpApiEndpoint.isSSE is not exported / not a function")
    const SSE = await loadSSE().catch((e) => viol(`HttpApiSSE module missing: ${e.message}`))
    for (const k of ["formatMessage", "formatDataMessage", "makeEventEncoder", "makeUnionEventEncoder", "makeEventDecoder", "makeUnionEventDecoder", "fromStream", "toResponse", "toStream"]) {
      if (typeof SSE[k] !== "function") viol(`HttpApiSSE.${k} is missing`)
    }
    const ep = mkSse("events", "/events").addSuccess(Ev)
    const api = mkApi(ep)
    const got: Array<unknown> = await withServer(
      api,
      (h) => h.handleStream("events", () => Stream.make({ n: 1 }, { n: 2 }, { n: 3 })),
      (client) =>
        Effect.gen(function*() {
          const s = yield* client.g.events()
          return yield* collect(s)
        })
    )
    if (show(got) !== show([{ n: 1 }, { n: 2 }, { n: 3 }])) {
      viol(`client stream of SSE endpoint (handleStream emitting {n:1},{n:2},{n:3}) expected [{"n":1},{"n":2},{"n":3}], observed ${show(got)}`)
    }
  })
})
