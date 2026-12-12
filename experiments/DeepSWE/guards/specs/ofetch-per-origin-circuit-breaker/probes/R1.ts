import { main, makeFetch, st, origin, run, repeat, fail, desc, expectReached, mustFailNormally } from "./lib.ts";
main(async ({ createFetch }) => {
  const cases: [string, any][] = [
    ["circuitBreaker omitted", {}],
    ["circuitBreaker: false", { circuitBreaker: false }],
    ["circuitBreaker: undefined", { circuitBreaker: undefined }],
    ["circuitBreaker: 0", { circuitBreaker: 0 }],
    ["circuitBreaker: null", { circuitBreaker: null }],
  ];
  for (const [label, extra] of cases) {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const url = origin() + "/x";
    const rs = await repeat(12, f, m.calls, url, { retry: false, ...extra });
    rs.forEach((r, i) => {
      if (r.kind === "blocked" || r.fetched !== 1)
        fail(`${label}: call ${i + 1} of 12 against an origin answering 500 was ${desc(r)}; with the option omitted/falsey no blocking may occur`);
    });
  }
  // failures made without the option must not be tracked: enabling it later starts from a clean state
  const m = makeFetch(() => st(500));
  const f = createFetch({ fetch: m.fetch });
  const url = origin() + "/x";
  for (const r of await repeat(8, f, m.calls, url, { retry: false })) mustFailNormally(r, "untracked call");
  expectReached(await run(f, m.calls, url, { retry: false, circuitBreaker: true }), "first call with circuitBreaker: true after 8 failing calls made without the option (those must not be tracked)");
});
