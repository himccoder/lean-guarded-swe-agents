import { HttpApi, HttpApiEndpoint, HttpApiGroup, OpenApi } from "@effect/platform"
import { it } from "vitest"
import { Schema } from "effect"
import { mkSse, runCase, show, TickA, TickB, viol } from "./zz_guard_lib.js"

class Evt extends Schema.Class<Evt>("ZzEvt")({ zzEventField: Schema.Number }) {}

it("R13", { timeout: 200000 }, async () => {
  await runCase("OpenAPI describes SSE endpoints as text/event-stream", async () => {
    const mk = (schema: any, extra?: any) => {
      let g: any = HttpApiGroup.make("g").add(mkSse("events", "/events").addSuccess(schema))
      if (extra) g = g.add(extra)
      return OpenApi.fromApi(HttpApi.make("zzapi").add(g)) as any
    }
    const plain = HttpApiEndpoint.get("plain", "/plain").addSuccess(Schema.Struct({ zzPlainField: Schema.Number }))
    const spec = mk(Evt, plain)
    const ok = spec.paths?.["/events"]?.get?.responses?.["200"]
    if (!ok) viol(`OpenApi.fromApi(api with SSE endpoint GET /events): expected paths["/events"].get.responses["200"], observed ${show(Object.keys(spec.paths ?? {}))}`)
    const content = ok.content ?? {}
    if (!content["text/event-stream"]) viol(`SSE endpoint 200 response expected content type "text/event-stream", observed content types ${show(Object.keys(content))}`)
    if (content["application/json"]) viol(`SSE endpoint 200 response expected only "text/event-stream", also observed "application/json"`)
    const ser = JSON.stringify(content["text/event-stream"].schema ?? {})
    if (!ser.includes("ZzEvt") && !ser.includes("zzEventField")) viol(`text/event-stream schema expected to reference the event type (ZzEvt / its field zzEventField), observed ${ser.slice(0, 200)}`)
    const plainCt = Object.keys(spec.paths?.["/plain"]?.get?.responses?.["200"]?.content ?? {})
    if (show(plainCt) !== show(["application/json"])) viol(`ordinary endpoint in the same API expected content type application/json only, observed ${show(plainCt)}`)
    const u = mk(Schema.Union(TickA, TickB))
    const ser2 = JSON.stringify(u.paths["/events"].get.responses["200"].content?.["text/event-stream"]?.schema ?? null)
    if (!ser2.includes("TickA") || !ser2.includes("TickB")) viol(`union SSE endpoint: text/event-stream schema expected to reference both TickA and TickB, observed ${ser2.slice(0, 200)}`)
  })
})
