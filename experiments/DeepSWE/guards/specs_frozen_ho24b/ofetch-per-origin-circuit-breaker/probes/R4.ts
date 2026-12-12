import { main, makeFetch, st, origin, run, fail, expectBlocked, expectReached, mustFailNormally } from "./lib.ts";
main(async ({ createFetch }) => {
  const cb = { threshold: 2, cooldown: 1_000_000 };
  const o = { circuitBreaker: cb, retry: false };
  const form: Record<string, (u: string) => any> = {
    string: (u) => u,
    URL: (u) => new URL(u),
    Request: (u) => new Request(u),
  };
  // path is not part of the key; other origins are independent
  {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const A = origin("a");
    mustFailNormally(await run(f, m.calls, A + "/one", o), "failure on /one");
    mustFailNormally(await run(f, m.calls, A + "/two?q=1", o), "failure on /two");
    expectBlocked(await run(f, m.calls, A + "/three", o), `origin ${A}: failures on /one and /two, then request to /three`);
    expectBlocked(await run(f, m.calls, A + "/one", o), `origin ${A}: request to /one once the circuit is open`);
    const host = new URL(A).hostname;
    for (const other of [`http://${host}:8081/x`, `https://${host}/x`, `http://sub.${host}/x`, origin("b") + "/x"])
      expectReached(await run(f, m.calls, other, o), `different origin ${other} must not be affected by the open circuit of ${A}`);
  }
  // string / URL / Request inputs map to the same origin key
  const names = Object.keys(form);
  const pairs: [string, string][] = [["string", "URL"], ["URL", "Request"], ["Request", "string"]];
  for (const [x, y] of pairs) {
    for (const z of names) {
      const m = makeFetch(() => st(500));
      const f = createFetch({ fetch: m.fetch });
      const A = origin("m");
      mustFailNormally(await run(f, m.calls, form[x](A + "/a"), o), `failure via ${x}`);
      mustFailNormally(await run(f, m.calls, form[y](A + "/b"), o), `failure via ${y}`);
      expectBlocked(await run(f, m.calls, form[z](A + "/c"), o), `two failures (one via ${x} input, one via ${y} input) on ${A}, then a ${z} input to the same origin`);
    }
  }
  // each input form alone opens and blocks
  for (const x of names) {
    const m = makeFetch(() => st(500));
    const f = createFetch({ fetch: m.fetch });
    const A = origin("s");
    mustFailNormally(await run(f, m.calls, form[x](A + "/a"), o), `failure via ${x}`);
    mustFailNormally(await run(f, m.calls, form[x](A + "/a"), o), `failure via ${x}`);
    expectBlocked(await run(f, m.calls, form[x](A + "/a"), o), `two failures via ${x} input, third ${x} input`);
  }
});
