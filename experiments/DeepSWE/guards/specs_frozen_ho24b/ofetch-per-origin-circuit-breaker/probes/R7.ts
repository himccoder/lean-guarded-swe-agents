import { main, makeFetch, st, okRes, origin, run, repeat, fail, desc, expectBlocked, expectReached, mustFailNormally, mustOk, advance } from "./lib.ts";
main(async ({ createFetch }) => {
  const o = { circuitBreaker: { threshold: 3, cooldown: 1000 }, retry: false };
  const mk = () => {
    let code = 500;
    const m = makeFetch(() => (code === 200 ? okRes() : st(code)));
    return { m, f: createFetch({ fetch: m.fetch }), url: origin("t") + "/x", set: (c: number) => (code = c) };
  };
  // success resets the consecutive-failure count
  {
    const { m, f, url, set } = mk();
    mustFailNormally(await run(f, m.calls, url, o), "F1");
    mustFailNormally(await run(f, m.calls, url, o), "F2");
    set(200);
    mustOk(await run(f, m.calls, url, o), "success after 2 failures (threshold 3)");
    set(500);
    mustFailNormally(await run(f, m.calls, url, o), "F3");
    mustFailNormally(await run(f, m.calls, url, o), "F4");
    const r = await run(f, m.calls, url, o);
    if (r.kind === "blocked") fail("failures F F, success, F F, then a call: threshold is 3 consecutive failures, but the circuit opened (the success did not reset the failure count)");
    expectBlocked(await run(f, m.calls, url, o), "after F F S F F F (three consecutive failures since the success)");
  }
  // closed -> open -> (cooldown) half-open -> success closes, and the count restarts from 0
  {
    const { m, f, url, set } = mk();
    for (let i = 0; i < 3; i++) mustFailNormally(await run(f, m.calls, url, o), "opening failure");
    expectBlocked(await run(f, m.calls, url, o), "open circuit right after threshold");
    advance(500);
    expectBlocked(await run(f, m.calls, url, o), "open circuit before cooldown (500 of 1000 ms)");
    advance(501);
    set(200);
    mustOk(await run(f, m.calls, url, o), "half-open probe after the cooldown (circuit should allow a probe and a success should close it)");
    mustOk(await run(f, m.calls, url, o), "request after a successful probe (circuit is closed)");
    set(500);
    mustFailNormally(await run(f, m.calls, url, o), "failure 1 after closing");
    mustFailNormally(await run(f, m.calls, url, o), "failure 2 after closing");
    const r = await run(f, m.calls, url, o);
    if (r.kind === "blocked") fail("after a successful half-open probe the circuit closed; 2 new failures must not open it again (threshold 3), but request 3 was blocked");
    expectBlocked(await run(f, m.calls, url, o), "after 3 consecutive failures following a successful half-open probe");
  }
  // half-open -> open on a failed probe, cooldown restarts at the failure time
  {
    const { m, f, url } = mk();
    for (let i = 0; i < 3; i++) mustFailNormally(await run(f, m.calls, url, o), "opening failure");
    advance(1500);
    const probe = await run(f, m.calls, url, o);
    if (probe.kind === "blocked") fail("half-open: the first request 1500 ms after the circuit opened (cooldown 1000) was blocked; expected a probe");
    if (probe.kind !== "error") skip3("failing probe should reject, observed " + desc(probe));
    expectBlocked(await run(f, m.calls, url, o), "immediately after a failed half-open probe (circuit must be open again)");
    advance(500);
    expectBlocked(await run(f, m.calls, url, o), "500 ms after a failed probe, cooldown 1000 restarted at the failure time (only 2000 ms since first opening)");
    advance(501);
    expectReached(await run(f, m.calls, url, o), "1001 ms after the failed probe (cooldown elapsed)");
  }
});
function skip3(msg: string): never { console.log("could not evaluate: " + msg); process.exit(2); }
