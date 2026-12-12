import { it } from "vitest"
import { Effect, Stream } from "effect"
import { Ev, mkApi, mkSse, rawText, runCase, viol, withServer } from "./zz_guard_lib.js"

it("R5", { timeout: 250000 }, async () => {
  for (const mode of ["handleStream", "handle"]) {
    await runCase(`SSE response headers (${mode})`, async () => {
      const api = mkApi(mkSse("events", "/events").addSuccess(Ev))
      const r = await withServer(api,
        (h) => mode === "handleStream" ? h.handleStream("events", () => Stream.make({ n: 1 })) : h.handle("events", () => Effect.succeed(Stream.make({ n: 1 }))),
        (_c, http) => rawText(http, "/events"))
      const h = r.headers
      const bad: Array<string> = []
      if (r.status !== 200) bad.push(`status ${r.status}`)
      if (!String(h["content-type"] ?? "").toLowerCase().includes("text/event-stream")) bad.push(`content-type=${h["content-type"]}`)
      if (!String(h["cache-control"] ?? "").toLowerCase().includes("no-cache")) bad.push(`cache-control=${h["cache-control"]}`)
      if (String(h["connection"] ?? "").toLowerCase() !== "keep-alive") bad.push(`connection=${h["connection"]}`)
      if (bad.length) viol(`GET /events on an SSE endpoint (${mode}) expected status 200, content-type text/event-stream, cache-control no-cache, connection keep-alive; observed ${bad.join(", ")}`)
    })
  }
})
