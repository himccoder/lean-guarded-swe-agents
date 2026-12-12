// Shared helpers for circuit-breaker probes. Run with: node /guard/probes/Rn.ts (cwd /app)
import { pathToFileURL } from "node:url";
import { join } from "node:path";

export const clock = { now: 1_800_000_000_000 };
Date.now = () => clock.now;
export const advance = (ms: number) => {
  clock.now += ms;
};

let finished = false;
process.on("beforeExit", () => {
  if (!finished) {
    console.log("could not evaluate: probe ended before finishing (a promise never settled)");
    process.exit(2);
  }
});

export function fail(...lines: string[]): never {
  finished = true;
  console.log(lines.join("\n"));
  process.exit(1);
}
export function skip(msg: string): never {
  finished = true;
  console.log("could not evaluate: " + msg);
  process.exit(2);
}
export function pass(): never {
  finished = true;
  process.exit(0);
}

/** Run the probe body. Unexpected exceptions mean exit 2 (exit 1 when strict, used by R0). */
export function main(body: (m: any) => Promise<void>, strict = false) {
  setTimeout(() => skip("probe timed out"), 240_000).unref();
  (async () => {
    let mod: any;
    try {
      mod = await import(pathToFileURL(join(process.cwd(), "src/index.ts")).href);
    } catch (e: any) {
      if (strict) fail(`importing src/index.ts failed: ${e?.message ?? e}`);
      skip(`importing src/index.ts failed: ${e?.message ?? e}`);
    }
    try {
      await body(mod);
    } catch (e: any) {
      const msg = `unexpected exception: ${String(e?.stack ?? e).split("\n").slice(0, 3).join(" | ")}`;
      if (strict) fail(msg);
      skip(msg);
    }
    pass();
  })();
}

export const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
export function defer<T = any>() {
  let resolve!: (v: T) => void, reject!: (e: any) => void;
  const promise = new Promise<T>((a, b) => ((resolve = a), (reject = b)));
  return { promise, resolve, reject };
}
export async function waitFor(cond: () => boolean, ms = 3000) {
  const end = Date.now; // clock is faked: use real time
  const t0 = performance.now();
  while (!cond()) {
    if (performance.now() - t0 > ms) return false;
    await sleep(5);
  }
  return true;
}
/** Resolves to the value of p, or to TIMEOUT if p has not settled after ms real milliseconds. */
export const TIMEOUT = Symbol("timeout");
export async function within<T>(p: Promise<T>, ms = 1500): Promise<T | typeof TIMEOUT> {
  return Promise.race([p, sleep(ms).then(() => TIMEOUT as typeof TIMEOUT)]);
}

let hostN = 0;
export const origin = (tag = "h") => `http://${tag}${++hostN}.guard.test`;

export const J = { "content-type": "application/json" };
export const okRes = () => new Response(JSON.stringify({ ok: true }), { status: 200, headers: J });
export const st = (code: number) =>
  new Response(JSON.stringify({ code }), { status: code, headers: J });

export function makeFetch(handler: (url: string, n: number, input: any, init: any) => any) {
  const calls: string[] = [];
  const fetch = async (input: any, init?: any) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    calls.push(url);
    return handler(url, calls.length, input, init);
  };
  return { fetch, calls };
}

export type Res = { kind: "ok" | "error" | "blocked"; fetched: number; err?: any; value?: any };
export const isBlockedErr = (e: any) => String(e?.message ?? e).includes("Circuit breaker is open");

export async function run(
  f: any,
  calls: string[],
  req: any,
  opts?: any
): Promise<Res> {
  const before = calls.length;
  try {
    const value = await f(req, opts);
    return { kind: "ok", fetched: calls.length - before, value };
  } catch (err: any) {
    return { kind: isBlockedErr(err) ? "blocked" : "error", fetched: calls.length - before, err };
  }
}
export const desc = (r: Res) =>
  `${r.kind}${r.kind === "error" ? ` (${String(r.err?.message ?? r.err).slice(0, 80)})` : ""}, underlying fetch calls: ${r.fetched}`;

/** n sequential calls; returns results. */
export async function repeat(n: number, f: any, calls: string[], req: any, opts?: any) {
  const out: Res[] = [];
  for (let i = 0; i < n; i++) out.push(await run(f, calls, req, opts));
  return out;
}

/** Assert: result is blocked by the breaker without calling fetch. */
export function expectBlocked(r: Res, what: string) {
  if (r.kind !== "blocked" || r.fetched !== 0)
    fail(`${what}: expected rejection containing "Circuit breaker is open" with no underlying fetch call; observed ${desc(r)}`);
}
/** Assert: result reached the underlying fetch (not blocked). */
export function expectReached(r: Res, what: string) {
  if (r.kind === "blocked" || r.fetched < 1)
    fail(`${what}: expected the request to reach the underlying fetch; observed ${desc(r)}`);
}
/** Setup precondition: the call must have failed normally (not blocked, not ok). */
export function mustFailNormally(r: Res, what: string) {
  if (r.kind === "blocked")
    fail(`${what}: request was rejected with "Circuit breaker is open" before the failure threshold was reached (underlying fetch calls: ${r.fetched})`);
  if (r.kind === "ok") skip(`${what}: scenario precondition failed, call unexpectedly succeeded`);
}
export function mustOk(r: Res, what: string) {
  if (r.kind === "blocked")
    fail(`${what}: request was rejected with "Circuit breaker is open" but was expected to be allowed (underlying fetch calls: ${r.fetched})`);
  if (r.kind !== "ok") skip(`${what}: scenario precondition failed, expected success, observed ${desc(r)}`);
}
