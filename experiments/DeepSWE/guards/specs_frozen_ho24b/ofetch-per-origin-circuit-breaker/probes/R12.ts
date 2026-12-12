import { main, makeFetch, st, origin, run, fail, desc, expectBlocked, mustFailNormally, within, TIMEOUT } from "./lib.ts";
main(async ({ createFetch }) => {
  const m = makeFetch(() => st(500));
  const f = createFetch({ fetch: m.fetch });
  const url = origin("ff") + "/x";
  const cb = { threshold: 1, cooldown: 1_000_000 };
  mustFailNormally(await run(f, m.calls, url, { circuitBreaker: cb, retry: false }), "opening call");
  const before = m.calls.length;
  const variants: [string, any, any][] = [
    ["$fetch", f, { circuitBreaker: cb }],
    ["$fetch.raw", f.raw, { circuitBreaker: cb }],
    ["with default retry", f, { circuitBreaker: cb }],
    ["with retry: 3", f, { circuitBreaker: cb, retry: 3, retryDelay: 0 }],
    ["with ignoreResponseError: true", f, { circuitBreaker: cb, ignoreResponseError: true }],
    ["with circuitBreaker: true", f, { circuitBreaker: true }],
  ];
  for (const [name, fn, opts] of variants) {
    const r = await within(run(fn, m.calls, url, opts), 1500);
    if (r === TIMEOUT) fail(`open circuit, request (${name}): not rejected within 1.5 s; blocked requests must reject immediately`);
    if (r.kind === "ok") fail(`open circuit, request (${name}): resolved; expected rejection with "Circuit breaker is open"`);
    if (r.kind !== "blocked") fail(`open circuit, request (${name}): rejected with a message lacking "Circuit breaker is open": ${String(r.err?.message).slice(0, 100)}`);
  }
  if (m.calls.length !== before) fail(`open circuit: blocked requests must not call the underlying fetch; ${m.calls.length - before} extra call(s) observed`);
});
