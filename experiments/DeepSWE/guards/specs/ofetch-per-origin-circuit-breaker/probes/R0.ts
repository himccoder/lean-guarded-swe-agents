import { main, makeFetch, st, origin, run, repeat, fail, desc, expectBlocked } from "./lib.ts";
main(async ({ createFetch }) => {
  if (typeof createFetch !== "function") fail("createFetch is not exported from src/index.ts");
  const m = makeFetch(() => st(500));
  const f = createFetch({ fetch: m.fetch });
  const url = origin() + "/x";
  const rs = await repeat(5, f, m.calls, url, { circuitBreaker: true, retry: false });
  rs.forEach((r, i) => {
    if (r.kind === "blocked") fail(`$fetch(url, { circuitBreaker: true, retry: false }) against an origin answering 500: call ${i + 1} of 5 was blocked; expected all 5 to reach fetch (default threshold 5)`);
    if (r.kind !== "error") fail(`call ${i + 1}: expected a rejection for status 500, observed ${desc(r)}`);
  });
  expectBlocked(await run(f, m.calls, url, { circuitBreaker: true, retry: false }), "6th call after 5 consecutive 500 failures with circuitBreaker: true");
}, true);
