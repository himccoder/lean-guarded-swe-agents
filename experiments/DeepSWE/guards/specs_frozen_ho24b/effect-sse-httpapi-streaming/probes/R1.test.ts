import { HttpApiEndpoint, HttpApiSchema } from "@effect/platform"
import { it } from "vitest"
import { Schema } from "effect"
import { Ev, Mw, mkSse, runCase, skip, viol } from "./zz_guard_lib.js"

it("R1", { timeout: 200000 }, async () => {
  const E: any = HttpApiEndpoint
  await runCase("isSSE on sse() endpoints", async () => {
    if (typeof E.isSSE !== "function") skip("HttpApiEndpoint.isSSE is not a function")
    const ep = mkSse("events", "/events")
    if (E.isSSE(ep) !== true) viol("HttpApiEndpoint.isSSE(HttpApiEndpoint.sse('events','/events')) expected true, observed " + String(E.isSSE(ep)))
    const withSucc = ep.addSuccess(Ev)
    if (E.isSSE(withSucc) !== true) viol("isSSE(sse(...).addSuccess(schema)) expected true, observed " + String(E.isSSE(withSucc)))
  })
  await runCase("isSSE stays true through endpoint builder methods", async () => {
    if (typeof E.isSSE !== "function") skip("HttpApiEndpoint.isSSE is not a function")
    const steps: Record<string, (e: any) => any> = {
      addError: (e) => e.addError(Schema.String.annotations(HttpApiSchema.annotations({ status: 418 }))),
      setUrlParams: (e) => e.setUrlParams(Schema.Struct({ a: Schema.String })),
      setHeaders: (e) => e.setHeaders(Schema.Struct({ "x-a": Schema.String })),
      prefix: (e) => e.prefix("/v1"),
      middleware: (e) => e.middleware(Mw)
    }
    const bad: Array<string> = []
    for (const [k, f] of Object.entries(steps)) {
      let r: any
      try {
        r = f(mkSse("events", "/events").addSuccess(Ev))
      } catch (e: any) {
        skip(`${k} threw: ${e.message}`)
      }
      if (E.isSSE(r) !== true) bad.push(k)
    }
    if (bad.length) viol(`isSSE(...) returned false after chaining on an SSE endpoint: ${bad.join(", ")} (expected true)`)
  })
  await runCase("isSSE false for ordinary endpoints and for withSSE-annotated success schema", async () => {
    if (typeof E.isSSE !== "function") skip("HttpApiEndpoint.isSSE is not a function")
    const plain = E.get("plain", "/plain").addSuccess(Ev)
    if (E.isSSE(plain) !== false) viol("isSSE(HttpApiEndpoint.get(...).addSuccess(schema)) expected false, observed " + String(E.isSSE(plain)))
    const w = (HttpApiSchema as any).withSSE
    if (typeof w !== "function") skip("HttpApiSchema.withSSE is not a function")
    const marked = E.get("marked", "/marked").addSuccess(w(Ev))
    if (E.isSSE(marked) !== false) viol("isSSE(get endpoint whose success schema is HttpApiSchema.withSSE(schema)) expected false (only sse() marks an endpoint), observed " + String(E.isSSE(marked)))
    const post = E.post("p", "/p").addSuccess(Ev)
    if (E.isSSE(post) !== false) viol("isSSE(HttpApiEndpoint.post(...)) expected false")
  })
})
