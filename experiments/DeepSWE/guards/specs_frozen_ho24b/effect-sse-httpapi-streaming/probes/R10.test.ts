import { it } from "vitest"
import { Effect, Schema } from "effect"
import { Ev, loadSSE, runCase, show, TickA, TickB, viol } from "./zz_guard_lib.js"

it("R10", { timeout: 200000 }, async () => {
  const U = Schema.Union(TickA, TickB)
  const dec = async (f: any, arg: any): Promise<any> => {
    let e: any
    try { e = f(arg) } catch (err: any) { return { _tag: "Failure", err } }
    if (!Effect.isEffect(e)) viol("decoder(input) expected to return an Effect, observed " + typeof e)
    return await Effect.runPromise(Effect.exit(e) as any)
  }
  await runCase("makeEventDecoder", async () => {
    const SSE = await loadSSE()
    let x = await dec(SSE.makeEventDecoder(Ev), '{"n":1}')
    if (x._tag !== "Success" || show(x.value) !== show({ n: 1 })) viol(`makeEventDecoder(Struct({n:Number}))('{"n":1}') expected success {"n":1}, observed ${show(x)}`)
    x = await dec(SSE.makeEventDecoder(Schema.NumberFromString), '"5"')
    if (x._tag !== "Success" || x.value !== 5) viol(`makeEventDecoder(NumberFromString)('"5"') expected success 5 (schema-decoded), observed ${show(x)}`)
    x = await dec(SSE.makeEventDecoder(U), '{"_tag":"TickB","label":"x"}')
    if (x._tag !== "Success" || !(x.value instanceof TickB) || x.value.label !== "x") viol(`makeEventDecoder(Union(TickA,TickB)) on a TickB JSON expected a TickB instance, observed ${show(x)}`)
    x = await dec(SSE.makeEventDecoder(Ev), '{"n":"x"}')
    if (x._tag === "Success") viol(`makeEventDecoder(Struct({n:Number}))('{"n":"x"}') expected the Effect to fail (schema mismatch), observed success ${show(x.value)}`)
    x = await dec(SSE.makeEventDecoder(Ev), "not json")
    if (x._tag === "Success") viol(`makeEventDecoder(Struct({n:Number}))('not json') expected the Effect to fail, observed success`)
  })
  await runCase("makeUnionEventDecoder", async () => {
    const SSE = await loadSSE()
    const d = SSE.makeUnionEventDecoder(U)
    let x = await dec(d, { event: "TickB", data: '{"_tag":"TickB","label":"x"}' })
    if (x._tag !== "Success" || !(x.value instanceof TickB) || x.value.label !== "x") viol(`makeUnionEventDecoder(Union(TickA,TickB))({event:"TickB", data:'{"_tag":"TickB","label":"x"}'}) expected a TickB instance, observed ${show(x)}`)
    x = await dec(d, { event: "TickA", data: '{"_tag":"TickA","seq":9}' })
    if (x._tag !== "Success" || !(x.value instanceof TickA) || x.value.seq !== 9) viol(`makeUnionEventDecoder(...)({event:"TickA", data:'{"_tag":"TickA","seq":9}'}) expected a TickA instance, observed ${show(x)}`)
    x = await dec(SSE.makeUnionEventDecoder(Schema.Union(Schema.suspend(() => TickA), TickB)), { event: "TickA", data: '{"_tag":"TickA","seq":1}' })
    if (x._tag !== "Success" || !(x.value instanceof TickA)) viol(`makeUnionEventDecoder(Union(suspend(TickA),TickB)) with a TickA message expected a TickA instance, observed ${show(x)}`)
    x = await dec(SSE.makeUnionEventDecoder(Ev), { data: '{"n":1}' })
    if (x._tag !== "Success" || show(x.value) !== show({ n: 1 })) viol(`makeUnionEventDecoder(non-union Struct({n}))({data:'{"n":1}'}) expected success {"n":1}, observed ${show(x)}`)
    x = await dec(d, { event: "TickA", data: '{"_tag":"TickA","seq":"bad"}' })
    if (x._tag === "Success") viol(`makeUnionEventDecoder(Union(TickA,TickB)) on an invalid payload expected the Effect to fail, observed success`)
  })
})
