import { main, makeFetch, st, okRes, origin, run, repeat, fail, desc, expectBlocked, expectReached, mustFailNormally, advance, defer, waitFor, within, TIMEOUT } from "./lib.ts";
main(async ({ createFetch }) => {
  const mk = (cb: any, handler: any) => {
    const m = makeFetch(handler);
    return { m, f: createFetch({ fetch: m.fetch }), url: origin() + "/p", o: { circuitBreaker: cb, retry: false } };
  };
  // threshold
  for (const threshold of [1, 2, 3]) {
    const { m, f, url, o } = mk({ threshold, cooldown: 1000 }, () => st(500));
    for (let i = 0; i < threshold; i++) {
      if (i > 0) expectReached(await run(f, m.calls, url, o), `threshold ${threshold}: call ${i + 1}`);
      else mustFailNormally(await run(f, m.calls, url, o), "first failing call");
    }
    expectBlocked(await run(f, m.calls, url, o), `threshold ${threshold}: call after ${threshold} consecutive 500 failures`);
  }
  // cooldown
  for (const cooldown of [1000, 60_000]) {
    for (const [dt, allowed] of [[Math.floor(cooldown / 2), false], [cooldown + 1, true]] as const) {
      const { m, f, url, o } = mk({ threshold: 2, cooldown }, () => st(500));
      for (let i = 0; i < 2; i++) mustFailNormally(await run(f, m.calls, url, o), "opening call");
      advance(dt);
      const r = await run(f, m.calls, url, o);
      const w = `cooldown ${cooldown}: call ${dt} ms after the circuit opened`;
      allowed ? expectReached(r, w) : expectBlocked(r, w);
    }
  }
  // halfOpenMaxRequests
  for (const max of [2, 3]) {
    const gate = defer<Response>();
    const { m, f, url, o } = mk({ threshold: 1, cooldown: 1000, halfOpenMaxRequests: max }, (_u: string, n: number) => (n === 1 ? st(500) : gate.promise));
    mustFailNormally(await run(f, m.calls, url, o), "opening call");
    advance(1001);
    const ps = [];
    for (let i = 0; i < max; i++) ps.push(run(f, m.calls, url, o));
    if (!(await waitFor(() => m.calls.length === 1 + max)))
      fail(`halfOpenMaxRequests: ${max}: expected ${max} concurrent half-open probes to reach fetch; only ${m.calls.length - 1} did`);
    const extra = await within(run(f, m.calls, url, o));
    if (extra === TIMEOUT || extra.kind !== "blocked" || extra.fetched !== 0)
      fail(`halfOpenMaxRequests: ${max}: request number ${max + 1} while ${max} probes are in flight should be rejected immediately with "Circuit breaker is open"; observed ${extra === TIMEOUT ? "no settlement within 1.5 s" : desc(extra)}`);
    gate.resolve(okRes());
    await Promise.all(ps);
  }
  // failureStatusCodes custom list replaces the default
  {
    const { m, f, url, o } = mk({ threshold: 2, cooldown: 1000, failureStatusCodes: [418, 503] }, () => st(418));
    mustFailNormally(await run(f, m.calls, url, o), "418 call");
    mustFailNormally(await run(f, m.calls, url, o), "418 call");
    expectBlocked(await run(f, m.calls, url, o), "failureStatusCodes [418, 503]: call after two 418 responses");
  }
  {
    const { m, f, url, o } = mk({ threshold: 2, cooldown: 1000, failureStatusCodes: [418, 503] }, () => st(500));
    for (const r of await repeat(6, f, m.calls, url, o))
      if (r.kind === "blocked") fail("failureStatusCodes [418, 503]: status 500 is not in the list but repeated 500 responses opened the circuit");
  }
});
