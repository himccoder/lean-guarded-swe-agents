import * as P from "@effect/platform"
import { it } from "vitest"
import { runCase, viol } from "./zz_guard_lib.js"

it("R15", { timeout: 100000 }, async () => {
  await runCase("HttpApiSSE is exported from the package barrel", async () => {
    const m: any = (P as any).HttpApiSSE
    if (!m || typeof m.formatMessage !== "function") viol(`import { HttpApiSSE } from "@effect/platform" expected the HttpApiSSE module namespace (src/index.ts barrel), observed ${typeof m}`)
  })
})
