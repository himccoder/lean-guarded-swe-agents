import { HttpApiSchema } from "@effect/platform"
import { it } from "vitest"
import { Schema } from "effect"
import { Ev, runCase, skip, TickA, TickB, truthy, viol } from "./zz_guard_lib.js"

it("R2", { timeout: 200000 }, async () => {
  const H: any = HttpApiSchema
  await runCase("withSSE / getSSE on AST nodes", async () => {
    if (typeof H.withSSE !== "function") skip("HttpApiSchema.withSSE is not a function")
    if (typeof H.getSSE !== "function") skip("HttpApiSchema.getSSE is not a function")
    const table: Array<[string, any]> = [
      ["Struct", Ev],
      ["TaggedClass union", Schema.Union(TickA, TickB)],
      ["String", Schema.String]
    ]
    for (const [name, s] of table) {
      const w = H.withSSE(s)
      if (!truthy(H.getSSE(w.ast))) viol(`HttpApiSchema.getSSE(HttpApiSchema.withSSE(${name}).ast) expected a truthy marker, observed ${String(H.getSSE(w.ast))}`)
      if (truthy(H.getSSE(s.ast))) viol(`HttpApiSchema.getSSE(${name}.ast) on a schema never passed to withSSE expected falsy, observed ${String(H.getSSE(s.ast))}`)
    }
    // the annotated schema still decodes the same values
    const w = H.withSSE(Ev)
    const v = Schema.decodeUnknownSync(w)({ n: 1 })
    if (JSON.stringify(v) !== '{"n":1}') viol(`Schema.decodeUnknownSync(withSSE(Struct({n:Number})))({n:1}) expected {"n":1}, observed ${JSON.stringify(v)}`)
    if (truthy(H.getSSE(HttpApiSchema.Created.ast))) viol("getSSE(HttpApiSchema.Created.ast) expected falsy")
  })
})
