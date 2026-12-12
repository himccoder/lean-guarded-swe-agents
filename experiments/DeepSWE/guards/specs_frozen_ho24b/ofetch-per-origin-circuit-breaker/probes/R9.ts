import { main, makeFetch, st, okRes, origin, run, fail, desc, expectBlocked, expectReached, mustFailNormally, J } from "./lib.ts";
main(async ({ createFetch }) => {
  const cb = { threshold: 2, cooldown: 1_000_000 };
  // retries exhausted: exactly one failure per logical request
  {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const url = origin("rx") + "/x";
    const o = { circuitBreaker: cb, retry: 2, retryDelay: 0 };
    const r1 = await run(f, m.calls, url, o);
    if (r1.kind === "blocked") fail(`one logical request with retry: 2 against a 500 origin (threshold 2): the retries were rejected with "Circuit breaker is open" (a failure was counted per attempt); underlying fetch calls: ${r1.fetched}`);
    if (r1.kind !== "error" || r1.fetched !== 3) mustFailNormally(r1, "logical request 1");
    if (r1.fetched !== 3) { console.log(`could not evaluate: expected 3 attempts for retry: 2, observed ${r1.fetched}`); process.exit(2); }
    const r2 = await run(f, m.calls, url, o);
    if (r2.kind === "blocked" || r2.fetched < 1)
      fail(`after ONE logical request that failed after retries (3 attempts), threshold is 2, so the next logical request must still reach fetch; observed ${desc(r2)}`);
    expectBlocked(await run(f, m.calls, url, o), "third logical request after two failed logical requests (threshold 2)");
  }
  // retry that eventually succeeds is a success, no failure recorded
  {
    const m = makeFetch((_u, n) => (n % 2 === 1 ? st(500) : okRes()));
    const f = createFetch({ fetch: m.fetch });
    const url = origin("rs") + "/x";
    const o = { circuitBreaker: { threshold: 1, cooldown: 1_000_000 }, retry: 1, retryDelay: 0 };
    for (let i = 0; i < 3; i++) {
      const r = await run(f, m.calls, url, o);
      if (r.kind !== "ok" || r.fetched !== 2)
        fail(`logical request ${i + 1} (first attempt 500, retry 200, threshold 1): expected success after 2 fetch calls, with the first attempt's failure not counted; observed ${desc(r)}`);
    }
  }
  // parse / hook failures: not retried, one failure each
  const hookErr = () => { throw new Error("hook boom"); };
  const cases: [string, any, () => any, boolean][] = [
    ["parseResponse throws", { parseResponse: hookErr }, () => st(500), false],
    ["onResponse throws", { onResponse: hookErr }, () => st(500), false],
    ["onResponseError throws", { onResponseError: hookErr }, () => st(500), false],
    ["onRequestError throws (fetch rejects)", { onRequestError: hookErr }, () => { throw new TypeError("fetch failed"); }, false],
    ["invalid JSON body (response parsing error)", {}, () => new Response("{not json", { status: 200, headers: J }), false],
  ];
  for (const [name, extra, h] of cases) {
    const m = makeFetch(h);
    const f = createFetch({ fetch: m.fetch });
    const url = origin("pf") + "/x";
    const o = { circuitBreaker: cb, retry: 3, retryDelay: 0, ...extra };
    const r1 = await run(f, m.calls, url, o);
    if (r1.kind !== "error") mustFailNormally(r1, name);
    if (r1.fetched !== 1) fail(`${name}: with retry: 3 the failure is a parse/hook failure and must not be retried by the status-based retry logic; underlying fetch calls: ${r1.fetched}, expected 1`);
    const r2 = await run(f, m.calls, url, o);
    if (r2.kind === "blocked") fail(`${name}: one failed logical request (threshold 2) already opened the circuit`);
    expectBlocked(await run(f, m.calls, url, o), `${name}: third request after two failures`);
  }
});
