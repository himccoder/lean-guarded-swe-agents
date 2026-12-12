import { it } from "vitest"
import { Effect, Stream } from "effect"
import { collect, Ev, mkApi, mkSse, parseSSE, rawText, runCase, show, viol, withServer } from "./zz_guard_lib.js"

it("R7", { timeout: 250000 }, async () => {
  await runCase("non-union success schema: data-only messages (no event field)", async () => {
    const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
    const r: any = await withServer(api, (h) => h.handleStream("events", () => Stream.make({ n: 1 }, { n: 2 }, { n: 3 })),
      (client, http) => Effect.gen(function*() {
        const raw = yield* rawText(http, "/events")
        const got = yield* Effect.flatMap(client.g.events(), collect)
        return { raw, got }
      }))
    const blocks = parseSSE(r.raw.text)
    if (blocks.length !== 3) viol(`3 events of a plain Struct({n}) schema: expected 3 SSE messages, observed ${blocks.length}: ${JSON.stringify(r.raw.text).slice(0, 200)}`)
    const withEvent = blocks.filter((b) => b.event !== undefined)
    if (withEvent.length) viol(`plain Struct({n}) events have no _tag; expected messages without an 'event:' field, observed event=${show(withEvent[0].event)}`)
    const datas = blocks.map((b) => { try { return JSON.parse(b.data ?? "") } catch { return b.data } })
    if (show(datas) !== show([{ n: 1 }, { n: 2 }, { n: 3 }])) viol(`message data expected JSON of the events [{"n":1},{"n":2},{"n":3}], observed ${show(datas)}`)
  })
})
