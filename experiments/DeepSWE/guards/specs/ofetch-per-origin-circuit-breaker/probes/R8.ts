import { main, makeFetch, st, okRes, origin, run, fail, desc, expectBlocked, expectReached, mustFailNormally, mustOk, advance, defer, waitFor, within, sleep, TIMEOUT } from "./lib.ts";
main(async ({ createFetch }) => {
  const cb = { threshold: 1, cooldown: 1000, halfOpenMaxRequests: 1 };
  // second concurrent probe fails fast, while the first is still in flight; probe success closes
  {
    const gate = defer<Response>();
    const m = makeFetch((_u, n) => (n === 1 ? st(500) : gate.promise));
    const f = createFetch({ fetch: m.fetch });
    const url = origin("ho") + "/x";
    const o = { circuitBreaker: cb, retry: false };
    mustFailNormally(await run(f, m.calls, url, o), "opening call");
    advance(1001);
    const p1 = run(f, m.calls, url, o);
    if (!(await waitFor(() => m.calls.length === 2))) fail("the first request after the cooldown (half-open probe) never reached fetch");
    for (const variant of ["$fetch", "raw", "other path"]) {
      const target = variant === "other path" ? url + "2" : url;
      const r = await within(run(variant === "raw" ? f.raw : f, m.calls, target, o));
      if (r === TIMEOUT || r.kind !== "blocked" || r.fetched !== 0)
        fail(`half-open with halfOpenMaxRequests 1 and a probe in flight: additional request (${variant}) must be rejected immediately with "Circuit breaker is open" and no fetch call; observed ${r === TIMEOUT ? "no settlement within 1.5 s" : desc(r)}`);
    }
    gate.resolve(okRes());
    mustOk(await p1, "the half-open probe");
    expectReached(await run(f, m.calls, url, o), "request after the successful probe (circuit closed)");
  }
  // the probe keeps its slot across internal retries; the retry itself must not be blocked
  {
    let probeAttempts = 0;
    const m = makeFetch((_u, n) => {
      if (n === 1) return st(500); // opening call
      probeAttempts++;
      return probeAttempts === 1 ? st(500) : okRes();
    });
    const f = createFetch({ fetch: m.fetch });
    const url = origin("rt") + "/x";
    mustFailNormally(await run(f, m.calls, url, { circuitBreaker: cb, retry: false }), "opening call");
    advance(1001);
    const probe = run(f, m.calls, url, { circuitBreaker: cb, retry: 2, retryDelay: 400 });
    if (!(await waitFor(() => m.calls.length === 2))) fail("the half-open probe (retry: 2) never reached fetch");
    await sleep(100); // the first attempt got 500 and the probe is now waiting for its retry
    const during = await within(run(f, m.calls, url, { circuitBreaker: cb, retry: false }));
    if (during === TIMEOUT || during.kind !== "blocked" || during.fetched !== 0)
      fail(`half-open probe with retry: 2 is between its first attempt (500) and its retry; a second request must be rejected immediately with "Circuit breaker is open" (the probe keeps its slot for the full logical request); observed ${during === TIMEOUT ? "no settlement" : desc(during)}`);
    const pr = await probe;
    if (pr.kind === "blocked") fail('half-open probe: the internal retry of the probe was rejected with "Circuit breaker is open"; the retry belongs to the same logical request and must reach fetch');
    mustOk(pr, "half-open probe whose retry succeeds (the logical request succeeded)");
    if (m.calls.length !== 3) fail(`half-open probe with retry: expected 2 underlying fetch calls (attempt + retry), observed ${m.calls.length - 1}`);
    expectReached(await run(f, m.calls, url, { circuitBreaker: cb, retry: false }), "request after the probe's logical request succeeded (circuit closed)");
  }
});
