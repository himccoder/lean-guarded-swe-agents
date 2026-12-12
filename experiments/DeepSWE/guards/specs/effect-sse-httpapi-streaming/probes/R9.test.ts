import { it } from "vitest"
import { Effect, Schema } from "effect"
import { endsWithBlankLine, Ev, loadSSE, parseSSE, runCase, show, TickA, TickB, viol } from "./zz_guard_lib.js"

it("R9", { timeout: 200000 }, async () => {
  const U = Schema.Union(TickA, TickB)
  const enc = async (f: any, v: any): Promise<string> => {
    const e = f(v)
    if (!Effect.isEffect(e)) viol("encoder(value) expected to return an Effect, observed " + typeof e)
    return await Effect.runPromise(e as any) as string
  }
  await runCase("makeEventEncoder", async () => {
    const SSE = await loadSSE()
    const out = await enc(SSE.makeEventEncoder(Ev), { n: 1 })
    const b = parseSSE(out)
    if (!endsWithBlankLine(out) || b.length !== 1 || b[0].event !== undefined || show(JSON.parse(b[0].data ?? "null")) !== show({ n: 1 })) {
      viol(`makeEventEncoder(Struct({n:Number}))({n:1}) expected one data-only message with JSON {"n":1}, observed ${JSON.stringify(out)}`)
    }
    const out2 = await enc(SSE.makeEventEncoder(Schema.NumberFromString), 5)
    const b2 = parseSSE(out2)
    if (b2[0]?.data !== '"5"') viol(`makeEventEncoder(NumberFromString)(5) expected data of the schema-encoded value, JSON "\\"5\\"", observed ${JSON.stringify(out2)}`)
    const bad = await Effect.runPromise(Effect.exit(Effect.suspend(() => SSE.makeEventEncoder(Ev)({ n: "x" })) as any)) as any
    if (bad._tag === "Success") viol(`makeEventEncoder(Struct({n:Number}))({n:"x"}) expected the Effect to fail on an invalid value, observed success ${JSON.stringify(bad.value)}`)
  })
  await runCase("makeUnionEventEncoder", async () => {
    const SSE = await loadSSE()
    const table: Array<[string, any, any]> = [
      ["TaggedClass union, member B", new TickB({ label: "x" }), { _tag: "TickB", label: "x" }],
      ["TaggedClass union, member A", new TickA({ seq: 3 }), { _tag: "TickA", seq: 3 }]
    ]
    const f = SSE.makeUnionEventEncoder(U)
    for (const [label, v, expData] of table) {
      const out = await enc(f, v)
      const b = parseSSE(out)
      if (!endsWithBlankLine(out) || b.length !== 1 || b[0].event !== expData._tag || show(JSON.parse(b[0].data ?? "null")) !== show(expData)) {
        viol(`makeUnionEventEncoder(Union(TickA,TickB)) [${label}] expected event "${expData._tag}" and data ${show(expData)}, observed ${JSON.stringify(out)}`)
      }
    }
    const out = await enc(SSE.makeUnionEventEncoder(Schema.Union(Schema.suspend(() => TickA), TickB)), new TickA({ seq: 4 }))
    if (parseSSE(out)[0]?.event !== "TickA") viol(`makeUnionEventEncoder(Union(suspend(TickA),TickB)) with a TickA expected event "TickA", observed ${JSON.stringify(out)}`)
    const o2 = await enc(SSE.makeUnionEventEncoder(Ev), { n: 2 })
    const b2 = parseSSE(o2)
    if (b2.length !== 1 || b2[0].event !== undefined || show(JSON.parse(b2[0].data ?? "null")) !== show({ n: 2 })) {
      viol(`makeUnionEventEncoder(non-union Struct({n}))({n:2}) expected data-only message {"n":2}, observed ${JSON.stringify(o2)}`)
    }
  })
})
