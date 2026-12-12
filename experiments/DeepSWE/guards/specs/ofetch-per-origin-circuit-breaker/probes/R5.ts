import { main, makeFetch, st, origin, run, fail, expectBlocked, expectReached, mustFailNormally } from "./lib.ts";
main(async ({ createFetch }) => {
  const cb = { threshold: 2, cooldown: 1_000_000 };
  const o = { circuitBreaker: cb, retry: false };
  // relative string + baseURL (per-call option and via createFetch defaults); absolute and relative share a key
  {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const B = origin("base");
    mustFailNormally(await run(f, m.calls, "/x", { ...o, baseURL: B + "/api" }), "relative failure 1");
    mustFailNormally(await run(f, m.calls, "y", { ...o, baseURL: B }), "relative failure 2");
    expectBlocked(await run(f, m.calls, B + "/z", o), `two relative requests with baseURL ${B}, then absolute ${B}/z`);
    expectBlocked(await run(f, m.calls, "/q", { ...o, baseURL: B + "/v2" }), `relative request with baseURL ${B}/v2 once ${B} is open`);
    expectReached(await run(f, m.calls, "/x", { ...o, baseURL: origin("base") }), "relative request with a different baseURL origin");
  }
  {
    const m = makeFetch(() => st(500));
    const B = origin("dflt");
    const f = createFetch({ fetch: m.fetch, defaults: { baseURL: B, circuitBreaker: cb, retry: false } });
    mustFailNormally(await run(f, m.calls, "/x"), "relative failure 1 (baseURL in defaults)");
    mustFailNormally(await run(f, m.calls, "/y"), "relative failure 2 (baseURL in defaults)");
    expectBlocked(await run(f, m.calls, B + "/z"), `two relative failures with defaults.baseURL ${B}, then absolute ${B}/z`);
    expectBlocked(await run(f, m.calls, "/w"), "third relative request");
  }
  // onRequest rewrites the request URL: the effective origin is used
  const rewrites: [string, (to: string) => any][] = [
    ["string", (to) => to],
    ["URL", (to) => new URL(to)],
    ["Request", (to) => new Request(to)],
  ];
  for (const [name, mkReq] of rewrites) {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const A = origin("from"), B = origin("to");
    const hook = (ctx: any) => { ctx.request = mkReq(B + "/rewritten"); };
    mustFailNormally(await run(f, m.calls, A + "/x", { ...o, onRequest: hook }), "rewritten failure 1");
    mustFailNormally(await run(f, m.calls, A + "/x", { ...o, onRequest: hook }), "rewritten failure 2");
    if (!m.calls.every((u) => u.startsWith(B))) skip2(`onRequest rewriting to a ${name} did not reach the fetch with the rewritten URL: ${m.calls.join(",")}`);
    expectBlocked(await run(f, m.calls, B + "/direct", o), `two requests rewritten by onRequest (to a ${name}) from ${A} to ${B}, then a direct request to ${B}`);
    expectReached(await run(f, m.calls, A + "/direct", o), `direct request to ${A}: failures were recorded for the effective origin ${B}, not ${A}`);
    // open origin B: a request to a healthy origin rewritten to B is blocked; a request to B rewritten away is allowed
    const C = origin("ok");
    expectBlocked(await run(f, m.calls, C + "/x", { ...o, onRequest: hook }), `request to ${C} rewritten by onRequest to the open origin ${B}`);
    expectReached(await run(f, m.calls, B + "/x", { ...o, onRequest: (ctx: any) => { ctx.request = C + "/moved"; } }), `request to open origin ${B} rewritten by onRequest to ${C}`);
  }
  // onRequest changes options.baseURL of a relative request
  {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const A = origin("ba"), B = origin("bb");
    const hook = (ctx: any) => { ctx.options.baseURL = B; };
    const oo = { ...o, baseURL: A, onRequest: hook };
    mustFailNormally(await run(f, m.calls, "/x", oo), "failure 1");
    mustFailNormally(await run(f, m.calls, "/x", oo), "failure 2");
    expectBlocked(await run(f, m.calls, B + "/y", o), `relative requests whose baseURL was changed by onRequest from ${A} to ${B}, then direct request to ${B}`);
    expectReached(await run(f, m.calls, A + "/y", o), `direct request to ${A}`);
  }
});
function skip2(msg: string): never { console.log("could not evaluate: " + msg); process.exit(2); }
