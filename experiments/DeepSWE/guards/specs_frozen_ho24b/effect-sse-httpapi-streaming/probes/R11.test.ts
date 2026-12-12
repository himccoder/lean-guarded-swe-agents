import { HttpClientRequest, HttpClientResponse, HttpServerResponse } from "@effect/platform"
import { it } from "vitest"
import { Effect, Schema, Stream } from "effect"
import { isStream, bytesToString, collect, Ev, loadSSE, parseSSE, runCase, show, skip, TickA, TickB, viol } from "./zz_guard_lib.js"

const mkResp = (chunks: Array<string>) => {
  const enc = new TextEncoder()
  const rs = new ReadableStream({ start(c) { for (const ch of chunks) c.enqueue(enc.encode(ch)); c.close() } })
  return HttpClientResponse.fromWeb(HttpClientRequest.get("http://localhost/x"), new Response(rs, { headers: { "content-type": "text/event-stream" } }))
}
const looseDecoder = (x: any) => Effect.try(() => {
  let s: string = typeof x === "string" ? x : x.data
  try { return JSON.parse(s) } catch { return JSON.parse(parseSSE(s)[0].data ?? "") }
})

it("R11", { timeout: 250000 }, async () => {
  const U = Schema.Union(TickA, TickB)
  await runCase("fromStream encodes each element as an SSE message", async () => {
    const SSE = await loadSSE()
    const s = SSE.fromStream(Stream.make({ n: 1 }, { n: 2 }), SSE.makeEventEncoder(Ev))
    if (!isStream(s)) skip("fromStream did not return a Stream")
    const text = bytesToString(await Effect.runPromise(collect(s)))
    const b = parseSSE(text)
    if (show(b.map((m) => JSON.parse(m.data ?? "null"))) !== show([{ n: 1 }, { n: 2 }]) || b.some((m) => m.event !== undefined)) {
      viol(`fromStream(Stream.make({n:1},{n:2}), makeEventEncoder(Struct({n}))) expected two data-only messages {"n":1},{"n":2}, observed ${JSON.stringify(text)}`)
    }
    const items = [new TickB({ label: "q" }), new TickA({ seq: 1 })]
    const s2 = SSE.fromStream(Stream.fromIterable(items), SSE.makeUnionEventEncoder(U))
    const b2 = parseSSE(bytesToString(await Effect.runPromise(collect(s2))))
    if (show(b2.map((m) => m.event)) !== show(["TickB", "TickA"])) viol(`fromStream(stream of TickB,TickA, makeUnionEventEncoder(union)) expected events ["TickB","TickA"], observed ${show(b2.map((m) => m.event))}`)
    const s3 = SSE.fromStream(Stream.empty, SSE.makeEventEncoder(Ev))
    const t3 = bytesToString(await Effect.runPromise(collect(s3)))
    if (parseSSE(t3).length !== 0) viol(`fromStream(empty stream, encoder) expected no messages, observed ${JSON.stringify(t3)}`)
  })
  await runCase("toResponse builds an SSE HttpServerResponse", async () => {
    const SSE = await loadSSE()
    let r: any = SSE.toResponse(Stream.make({ n: 1 }, { n: 2 }), SSE.makeEventEncoder(Ev))
    if (Effect.isEffect(r)) r = await Effect.runPromise(r as any)
    if (!HttpServerResponse.isServerResponse(r)) skip("toResponse did not return an HttpServerResponse (or an Effect of one)")
    const web = HttpServerResponse.toWeb(r)
    const text = await web.text()
    const b = parseSSE(text)
    if (r.status !== 200 || show(b.map((m) => JSON.parse(m.data ?? "null"))) !== show([{ n: 1 }, { n: 2 }])) {
      viol(`toResponse(Stream.make({n:1},{n:2}), makeEventEncoder(Struct({n}))) expected status 200 and two messages {"n":1},{"n":2}, observed status ${r.status}, body ${JSON.stringify(text)}`)
    }
    if (!(web.headers.get("content-type") ?? "").includes("text/event-stream")) viol(`toResponse(...) expected content-type text/event-stream, observed ${web.headers.get("content-type")}`)
  })
  const body = (items: Array<unknown>) => items.map((i) => `data: ${JSON.stringify(i)}\n\n`).join("")
  const full = body([{ n: 1 }, { n: 2 }, { n: 3 }])
  const cases: Array<[string, Array<string>]> = [
    ["one chunk holding all messages", [full]],
    ["chunk boundary inside a message", [`data: {"n":1}\n\ndata: {"n"`, `:2}\n\ndata: {"n":3}\n\n`]],
    ["chunk boundary between the two newlines of the separator", [`data: {"n":1}\n\ndata: {"n":2}\n`, `\ndata: {"n":3}\n\n`]],
    ["one chunk per character", full.split("")],
    ["three chunks cut at arbitrary offsets", [full.slice(0, 5), full.slice(5, 23), full.slice(23)]]
  ]
  for (const [label, chunks] of cases) {
    await runCase(`toStream buffers partial chunks: ${label}`, async () => {
      const SSE = await loadSSE()
      const s = SSE.toStream(mkResp(chunks), looseDecoder)
      if (!isStream(s)) skip("toStream did not return a Stream")
      const got = await Effect.runPromise(collect(s))
      if (show(got) !== show([{ n: 1 }, { n: 2 }, { n: 3 }])) viol(`toStream(response, decoder) with body chunks ${show(chunks)} expected decoded [{"n":1},{"n":2},{"n":3}], observed ${show(got)}`)
    })
  }
})
