import { HttpApiEndpoint } from "@effect/platform"
import { it } from "vitest"
import { Effect, Schema, Stream } from "effect"
import { collect, mkApi, mkSse, rawText, runCase, show, viol, withServer } from "./zz_guard_lib.js"

const Out = Schema.Struct({ n: Schema.Number, label: Schema.String })

it("R14", { timeout: 250000 }, async () => {
  await runCase("SSE endpoint request side (urlParams, headers) and ordinary endpoints in the same group", async () => {
    const sse = mkSse("count", "/count")
      .setUrlParams(Schema.Struct({ count: Schema.NumberFromString }))
      .setHeaders(Schema.Struct({ "x-zz": Schema.String }))
      .addSuccess(Out)
    const plain = HttpApiEndpoint.get("plain", "/plain").addSuccess(Schema.Struct({ ok: Schema.Boolean }))
    const api = mkApi(sse, plain)
    const r: any = await withServer(api,
      (h) => h
        .handleStream("count", ({ urlParams, headers }: any) =>
          Stream.make({ n: typeof urlParams.count === "number" ? urlParams.count : -1, label: String(headers["x-zz"]) }))
        .handle("plain", () => Effect.succeed({ ok: true })),
      (client, http) => Effect.gen(function*() {
        const events = yield* Effect.flatMap(client.g.count({ urlParams: { count: 3 }, headers: { "x-zz": "hv" } }), collect)
        const plainVal = yield* client.g.plain()
        const bad = yield* http.get("/count?count=abc", { headers: { "x-zz": "hv" } } as any).pipe(Effect.map((x: any) => x), Effect.orElse(() => Effect.succeed(undefined as any)))
        const plainRaw = yield* rawText(http, "/plain")
        return { events, plainVal, badStatus: bad?.status, badCt: bad?.headers?.["content-type"], plainRaw }
      }))
    if (show(r.events) !== show([{ n: 3, label: "hv" }])) viol(`SSE endpoint with urlParams {count: NumberFromString} and header x-zz: client.g.count({urlParams:{count:3}, headers:{"x-zz":"hv"}}) expected [{"n":3,"label":"hv"}] (decoded number, header), observed ${show(r.events)}`)
    if (show(r.plainVal) !== show({ ok: true })) viol(`ordinary GET endpoint in the same group as an SSE endpoint expected {"ok":true}, observed ${show(r.plainVal)}`)
    if (!String(r.plainRaw.headers["content-type"] ?? "").includes("application/json") || String(r.plainRaw.headers["content-type"]).includes("event-stream")) viol(`ordinary endpoint expected content-type application/json, observed ${r.plainRaw.headers["content-type"]}`)
    if (r.badStatus !== 400 || String(r.badCt ?? "").includes("event-stream")) viol(`GET /count?count=abc (undecodable urlParams) expected status 400 and no event-stream, observed status ${r.badStatus} content-type ${r.badCt}`)
  })
})
