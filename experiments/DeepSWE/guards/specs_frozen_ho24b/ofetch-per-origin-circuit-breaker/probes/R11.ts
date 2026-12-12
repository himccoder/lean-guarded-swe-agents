import { main, makeFetch, st, okRes, origin, run, fail, desc, expectBlocked, expectReached, mustFailNormally, mustOk, advance, defer, waitFor, sleep } from "./lib.ts";
main(async ({ createFetch }) => {
  // non-listed rejected status does not reset the streak
  {
    const seq = [500, 500, 404, 500];
    const m = makeFetch((_u, n) => st(seq[n - 1] ?? 500));
    const f = createFetch({ fetch: m.fetch });
    const url = origin("ns") + "/x";
    const o = { circuitBreaker: { threshold: 3, cooldown: 1_000_000 }, retry: false };
    for (let i = 0; i < 4; i++) {
      const r = await run(f, m.calls, url, o);
      if (r.kind === "blocked") fail(`sequence 500, 500, 404, 500 with threshold 3: request ${i + 1} was blocked too early (the 404 is not a listed status and must not count as a failure)`);
      if (r.kind !== "error") mustFailNormally(r, `request ${i + 1}`);
    }
    expectBlocked(await run(f, m.calls, url, o), "after 500, 500, 404, 500 (the rejected non-listed 404 must not reset the failure streak, so 3 failures = threshold)");
  }
  // non-listed rejected status does not close half-open
  {
    const gate = defer<Response>();
    const m = makeFetch((_u, n) => (n === 1 ? st(500) : n === 2 ? st(404) : gate.promise));
    const f = createFetch({ fetch: m.fetch });
    const url = origin("nh") + "/x";
    const o = { circuitBreaker: { threshold: 1, cooldown: 1000, halfOpenMaxRequests: 1 }, retry: false };
    mustFailNormally(await run(f, m.calls, url, o), "opening call");
    advance(1001);
    const probe = await run(f, m.calls, url, o);
    if (probe.kind !== "error" || probe.fetched !== 1) { console.log(`could not evaluate: probe with 404 expected a normal rejection; observed ${desc(probe)}`); process.exit(2); }
    const a = run(f, m.calls, url, o), b = run(f, m.calls, url, o);
    await sleep(300);
    const reached = m.calls.length - 2;
    gate.resolve(okRes());
    await Promise.all([a, b]);
    if (reached >= 2) fail("half-open probe answered 404 (rejected, status not in failureStatusCodes): the circuit must not be treated as success and closed, but two concurrent following requests (halfOpenMaxRequests 1) both reached fetch, as in the closed state");
  }
  // listed statuses count with ignoreResponseError: true
  {
    const m = makeFetch(() => st(503));
    const f = createFetch({ fetch: m.fetch });
    const url = origin("ig") + "/x";
    const o = { circuitBreaker: { threshold: 2, cooldown: 1000 }, retry: false, ignoreResponseError: true };
    for (let i = 0; i < 2; i++) {
      const r = await run(f, m.calls, url, o);
      if (r.kind !== "ok" || r.fetched !== 1) { if (r.kind === "blocked") fail(`ignoreResponseError: true, request ${i + 1} (threshold 2) was blocked too early`); console.log(`could not evaluate: ignoreResponseError: true should resolve with the 503 response; observed ${desc(r)}`); process.exit(2); }
    }
    expectBlocked(await run(f, m.calls, url, o), "ignoreResponseError: true with two 503 responses (listed status) and threshold 2: third request");
    // failed probe with ignoreResponseError reopens the circuit
    advance(1001);
    const probe = await run(f, m.calls, url, o);
    if (probe.kind === "blocked") fail("after the cooldown the probe request was blocked");
    expectBlocked(await run(f, m.calls, url, o), "half-open probe answered 503 with ignoreResponseError: true counts as a failed probe, so the circuit must be open again immediately");
  }
});
