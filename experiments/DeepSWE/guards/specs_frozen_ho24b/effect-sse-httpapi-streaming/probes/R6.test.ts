import { it } from "vitest"
import { Effect, Schema, Stream } from "effect"
import { collect, mkApi, mkSse, parseSSE, rawText, runCase, show, TickA, TickB, viol, withServer } from "./zz_guard_lib.js"

const S1 = Schema.TaggedStruct("S1", { x: Schema.Number })
const S2 = Schema.TaggedStruct("S2", { x: Schema.Number }).pipe(Schema.filter(() => true))
const S3 = Schema.transform(Schema.TaggedStruct("S3", { x: Schema.Number }), Schema.TaggedStruct("S3", { x: Schema.Number }), {
  strict: true, decode: (v) => v, encode: (v) => v
})
const forms: Array<[string, any, any, any]> = [
  ["Schema.TaggedClass", TickA, new TickA({ seq: 1 }), { _tag: "TickA", seq: 1 }],
  ["Schema.TaggedStruct", S1, { _tag: "S1", x: 5 }, { _tag: "S1", x: 5 }],
  ["suspended member", Schema.suspend(() => TickA), new TickA({ seq: 2 }), { _tag: "TickA", seq: 2 }],
  ["refinement-wrapped member", S2, { _tag: "S2", x: 6 }, { _tag: "S2", x: 6 }],
  ["transformed member", S3, { _tag: "S3", x: 7 }, { _tag: "S3", x: 7 }]
]

it("R6", { timeout: 290000 }, async () => {
  for (const [name, member, value, encoded] of forms) {
    await runCase(`union event: from _tag, member form: ${name}`, async () => {
      const other = new TickB({ label: "other" })
      const U = Schema.Union(member, TickB)
      const api = mkApi(mkSse("events", "/events").addSuccess(U))
      const items = [value, other, value]
      const r: any = await withServer(api, (h) => h.handleStream("events", () => Stream.fromIterable(items)),
        (client, http) => Effect.gen(function*() {
          const raw = yield* rawText(http, "/events")
          const got = yield* Effect.flatMap(client.g.events(), collect)
          return { raw, got }
        }))
      const blocks = parseSSE(r.raw.text)
      const tags = [encoded._tag, "TickB", encoded._tag]
      if (blocks.length !== 3) viol(`union [${name}, TickB] streamed 3 events; expected 3 SSE messages, observed ${blocks.length}: ${JSON.stringify(r.raw.text).slice(0, 200)}`)
      const evs = blocks.map((b) => b.event)
      if (show(evs) !== show(tags)) viol(`union [${name}, TickB] events ${show(tags)} expected as the SSE 'event:' fields (from _tag), observed ${show(evs)}`)
      let d0: any
      try { d0 = JSON.parse(blocks[0].data ?? "") } catch { viol(`first message data is not JSON: ${blocks[0].data}`) }
      if (show(d0) !== show(encoded)) viol(`union [${name}, TickB] first event data expected ${show(encoded)}, observed ${show(d0)}`)
      if (show(r.got) !== show(items)) viol(`client stream for union [${name}, TickB] expected ${show(items)}, observed ${show(r.got)}`)
    })
  }
})
