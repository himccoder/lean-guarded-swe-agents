// Shared helpers for guard probes (copied to packages/platform-node/test/zz_guard_lib.ts by lib.sh).
import {
  HttpApi,
  HttpApiBuilder,
  HttpApiClient,
  HttpApiEndpoint,
  HttpApiGroup,
  HttpApiMiddleware,
  HttpClient
} from "@effect/platform"
import { NodeHttpServer } from "@effect/platform-node"
import { Context, Effect, Layer, Schema, Stream } from "effect"
import * as fs from "node:fs"

export class Viol extends Error {}
export class Skip extends Error {}
export const viol = (m: string): never => {
  throw new Viol(m)
}
export const skip = (m: string): never => {
  throw new Skip(m)
}

export const strict = process.env.GUARD_STRICT === "1" // R0: any failure is a violation
const results: Array<{ name: string; status: "ok" | "viol" | "skip"; msg: string }> = []
const flush = () => {
  const dir = process.env.GUARD_TMP ?? "/tmp"
  fs.writeFileSync(`${dir}/verdict.json`, JSON.stringify(results))
}
export const runCase = async (name: string, f: () => Promise<void>) => {
  try {
    await f()
    results.push({ name, status: "ok", msg: "" })
  } catch (e: any) {
    const msg = String(e?.message ?? e).slice(0, 400)
    if (e instanceof Viol) results.push({ name, status: "viol", msg })
    else if (strict) results.push({ name, status: "viol", msg: `${msg}` })
    else results.push({ name, status: "skip", msg: e instanceof Skip ? msg : `unexpected error: ${msg}` })
  }
  flush()
}

export const run = <A, E>(eff: Effect.Effect<A, E, any>): Promise<A> => Effect.runPromise(eff as any)

export const loadSSE = async (): Promise<any> => {
  try {
    const m: any = await import("@effect/platform/HttpApiSSE")
    return m
  } catch (e: any) {
    return skip(`module @effect/platform/HttpApiSSE could not be imported: ${String(e?.message ?? e).slice(0, 200)}`)
  }
}

// ---- fixtures
export class TickA extends Schema.TaggedClass<TickA>()("TickA", { seq: Schema.Number }) {}
export class TickB extends Schema.TaggedClass<TickB>()("TickB", { label: Schema.String }) {}
export const Ev = Schema.Struct({ n: Schema.Number })
export class Svc extends Context.Tag("zzGuardSvc")<Svc, { readonly label: string }>() {}
export class Who extends Context.Tag("zzGuardWho")<Who, { readonly name: string }>() {}
export class Mw extends HttpApiMiddleware.Tag<Mw>()("zzGuardMw", { provides: Who }) {}
export const MwLive = Layer.succeed(Mw, Effect.succeed({ name: "mw" }) as any)
export const SvcLive = Layer.succeed(Svc, { label: "svc" })

// ---- SSE endpoint construction (tolerant of the constructor's exact call shape)
export const mkSse = (name: string, path: `/${string}`): any => {
  const E: any = HttpApiEndpoint
  if (typeof E.sse !== "function") return skip("HttpApiEndpoint.sse is not a function")
  const attempts: Array<() => any> = [
    () => E.sse(name, path),
    () => E.sse(name)(Object.assign([path], { raw: [path] }) as any),
    () => E.sse("GET", name, path)
  ]
  for (const a of attempts) {
    try {
      const ep = a()
      if (HttpApiEndpoint.isHttpApiEndpoint(ep) && ep.path === path && ep.name === name) return ep
    } catch (_) {
      // try next form
    }
  }
  return skip("could not build an SSE endpoint with HttpApiEndpoint.sse(name, path)")
}

export const mkApi = (...eps: Array<any>) =>
  HttpApi.make("zzapi").add(eps.reduce((g: any, e: any) => g.add(e), HttpApiGroup.make("g")))

type Handlers = (h: any) => any
// Serve `api` with group "g" implemented by `impl`, then run `body(client, http)`.
export const withServer = <A>(
  api: any,
  impl: Handlers,
  body: (client: any, http: HttpClient.HttpClient) => Effect.Effect<A, any, any>,
  extra: ReadonlyArray<Layer.Layer<any, any, any>> = []
): Promise<A> => {
  const group0 = HttpApiBuilder.group(api, "g", impl)
  const group = extra.length > 0 ? Layer.provide(group0, extra as any) : group0
  const apiLayer = Layer.provide(HttpApiBuilder.api(api), [group, ...extra] as any)
  const live = HttpApiBuilder.serve().pipe(
    Layer.provide(apiLayer as any),
    Layer.provideMerge(NodeHttpServer.layerTest)
  )
  const eff = Effect.gen(function*() {
    const client: any = yield* HttpApiClient.make(api as any)
    const http = yield* HttpClient.HttpClient
    return yield* body(client, http)
  })
  return Effect.runPromise(Effect.provide(eff, live as any) as any) as Promise<A>
}

export const collect = <A>(s: any): Effect.Effect<Array<A>, any, any> =>
  Effect.map(Stream.runCollect(s as Stream.Stream<A, any, any>), (c) => Array.from(c))

// ---- SSE wire parsing (per the SSE format: `field:value`, one optional space after the colon)
export interface Parsed {
  data: string | undefined
  event: string | undefined
  id: string | undefined
  retry: string | undefined
  raw: string
}
export const parseSSE = (text: string): Array<Parsed> => {
  const blocks = text.split(/\r\n\r\n|\n\n|\r\r/).filter((b) => b.trim() !== "")
  return blocks.map((raw) => {
    const m: Parsed = { data: undefined, event: undefined, id: undefined, retry: undefined, raw }
    const data: Array<string> = []
    for (const line of raw.split(/\r\n|\n|\r/)) {
      if (line === "" || line.startsWith(":")) continue
      const i = line.indexOf(":")
      const field = i < 0 ? line : line.slice(0, i)
      let value = i < 0 ? "" : line.slice(i + 1)
      if (value.startsWith(" ")) value = value.slice(1)
      if (field === "data") data.push(value)
      else if (field === "event") m.event = value
      else if (field === "id") m.id = value
      else if (field === "retry") m.retry = value
    }
    if (data.length > 0) m.data = data.join("\n")
    return m
  })
}
export const endsWithBlankLine = (s: string) => /(\r\n\r\n|\n\n|\r\r)$/.test(s)

export const bytesToString = (chunks: ReadonlyArray<unknown>): string => {
  const dec = new TextDecoder()
  return chunks.map((c) => (typeof c === "string" ? c : c instanceof Uint8Array ? dec.decode(c) : String(c))).join("")
}

const canon = (k: string, v: any): any =>
  v !== null && typeof v === "object" && !Array.isArray(v)
    ? Object.fromEntries(Object.keys(v).sort().map((x) => [x, v[x]]))
    : v
// canonical (key-sorted) JSON, so comparisons ignore key order
export const show = (x: unknown) => {
  try {
    return JSON.stringify(x, canon)
  } catch (_) {
    return String(x)
  }
}
export const isStream = (x: unknown): boolean => x !== null && typeof x === "object" && Stream.StreamTypeId in (x as any)

export const truthy = (x: any): boolean => {
  if (x !== null && typeof x === "object" && (x._tag === "None" || x._tag === "Some")) return x._tag === "Some"
  return !!x
}
export const rawText = (http: HttpClient.HttpClient, path: string) =>
  Effect.gen(function*() {
    const res = yield* http.get(path)
    const text = yield* res.text
    return { res, text, status: res.status, headers: res.headers as Record<string, string> }
  })
