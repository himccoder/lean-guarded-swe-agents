import { main, makeFetch, st, okRes, origin, run, repeat, fail, desc, expectBlocked, expectReached, mustFailNormally, mustOk, advance, defer, waitFor, within, TIMEOUT } from "./lib.ts";
const LISTED = [408, 409, 425, 429, 500, 502, 503, 504];
const NOT_LISTED = [400, 401, 403, 404, 418, 422, 501, 505];
main(async ({ createFetch }) => {
  const O = { circuitBreaker: true, retry: false };
  // threshold = 5
  {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const url = origin() + "/t";
    const rs = await repeat(5, f, m.calls, url, O);
    rs.forEach((r, i) => i < 5 && mustFailNormally(r, `default threshold: failing call ${i + 1} of 5`));
    expectBlocked(await run(f, m.calls, url, O), "default threshold 5: 6th call");
    // opened exactly at 5, not earlier
    const m2 = makeFetch(() => st(500));
    const f2 = createFetch({ fetch: m2.fetch });
    const u2 = origin() + "/t";
    for (let i = 0; i < 4; i++) mustFailNormally(await run(f2, m2.calls, u2, O), "default threshold");
    expectReached(await run(f2, m2.calls, u2, O), "default threshold 5: 5th call (only 4 failures so far)");
  }
  // cooldown = 30000
  for (const [dt, allowed] of [[29_000, false], [30_001, true]] as const) {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const url = origin() + "/c";
    for (let i = 0; i < 5; i++) mustFailNormally(await run(f, m.calls, url, O), "default cooldown");
    advance(dt);
    const r = await run(f, m.calls, url, O);
    if (allowed) expectReached(r, `default cooldown 30000: call ${dt} ms after the circuit opened`);
    else expectBlocked(r, `default cooldown 30000: call ${dt} ms after the circuit opened`);
  }
  // halfOpenMaxRequests = 1 (concurrent probes)
  {
    const gate = defer<Response>();
    const m = makeFetch((_u, n) => (n <= 5 ? st(500) : gate.promise));
    const f = createFetch({ fetch: m.fetch });
    const url = origin() + "/h";
    for (let i = 0; i < 5; i++) mustFailNormally(await run(f, m.calls, url, O), "default half-open");
    advance(30_001);
    const p1 = run(f, m.calls, url, O);
    if (!(await waitFor(() => m.calls.length === 6))) fail("default halfOpenMaxRequests: first request after the default cooldown (the half-open probe) never reached fetch");
    const r2 = await within(run(f, m.calls, url, O));
    if (r2 === TIMEOUT || r2.kind !== "blocked" || r2.fetched !== 0)
      fail(`default halfOpenMaxRequests = 1: second concurrent request while the probe is in flight should be rejected immediately with "Circuit breaker is open" without calling fetch; observed ${r2 === TIMEOUT ? "no settlement within 1.5 s" : desc(r2)}`);
    gate.resolve(okRes());
    await p1;
  }
  // failureStatusCodes default list
  for (const code of LISTED) {
    const m = makeFetch(() => st(code));
    const f = createFetch({ fetch: m.fetch });
    const url = origin() + "/s";
    for (let i = 0; i < 5; i++) mustFailNormally(await run(f, m.calls, url, O), `status ${code} call ${i + 1}`);
    expectBlocked(await run(f, m.calls, url, O), `default failureStatusCodes: 6th call after five ${code} responses`);
  }
  for (const code of NOT_LISTED) {
    const m = makeFetch(() => st(code));
    const f = createFetch({ fetch: m.fetch });
    const url = origin() + "/s";
    const rs = await repeat(9, f, m.calls, url, O);
    rs.forEach((r, i) => {
      if (r.kind === "blocked") fail(`default failureStatusCodes: status ${code} is not listed, but call ${i + 1} was rejected with "Circuit breaker is open"`);
    });
  }
});
