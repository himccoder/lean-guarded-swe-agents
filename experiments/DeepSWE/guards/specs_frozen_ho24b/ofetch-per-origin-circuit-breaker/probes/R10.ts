import { main, makeFetch, st, okRes, origin, run, fail, desc, expectBlocked, expectReached, mustFailNormally, J } from "./lib.ts";
main(async ({ createFetch }) => {
  const boom = () => { throw new Error("hook boom"); };
  const consumed = async () => { const r = new Response('{"a":1}', { status: 200, headers: J }); await r.text(); return r; };
  const cases: [string, any, () => any][] = [
    ["network/fetch rejection", {}, () => { throw new TypeError("fetch failed"); }],
    ["body-read error (response body already consumed, json)", {}, consumed],
    ["body-read error (response body already consumed, responseType text)", { responseType: "text" }, consumed],
    ["response parsing error (invalid JSON)", {}, () => new Response("{not json", { status: 200, headers: J })],
    ["parseResponse throws", { parseResponse: boom }, () => okRes()],
    ["onRequestError throws", { onRequestError: boom }, () => { throw new TypeError("fetch failed"); }],
    ["onResponse throws", { onResponse: boom }, () => okRes()],
    ["onResponseError throws (status 404, not a listed status)", { onResponseError: boom }, () => st(404)],
  ];
  for (const [name, extra, h] of cases) {
    const m = makeFetch(h);
    const f = createFetch({ fetch: m.fetch });
    const url = origin("fa") + "/x";
    const o = { circuitBreaker: { threshold: 1, cooldown: 1_000_000 }, retry: false, ...extra };
    const r1 = await run(f, m.calls, url, o);
    if (r1.kind === "blocked") fail(`${name}: first request was blocked`);
    if (r1.kind !== "error") { console.log(`could not evaluate: ${name}: scenario did not reject (${desc(r1)})`); process.exit(2); }
    expectBlocked(await run(f, m.calls, url, o), `${name} counts as a circuit failure: with threshold 1, the request after one such failure`);
  }
});
