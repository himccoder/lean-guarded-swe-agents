import { main, makeFetch, st, origin, run, fail, expectBlocked, expectReached, mustFailNormally } from "./lib.ts";
main(async (mod) => {
  const { createFetch } = mod;
  const cb = { threshold: 3, cooldown: 1_000_000 };
  const o = { circuitBreaker: cb, retry: false };
  // parent, child, sibling, grandchild share state
  {
    const m = makeFetch(() => st(500));
    const parent = createFetch({ fetch: m.fetch });
    const c1 = parent.create({});
    const c2 = parent.create({ headers: { "x-a": "1" } });
    const g = c2.create({ retry: false });
    const A = origin("sh");
    mustFailNormally(await run(c1, m.calls, A + "/a", o), "failure via child 1");
    mustFailNormally(await run(c2, m.calls, A + "/b", o), "failure via child 2");
    mustFailNormally(await run(g, m.calls, A + "/c", o), "failure via grandchild");
    for (const [n, c] of [["parent", parent], ["child 1", c1], ["child 2", c2], ["grandchild", g]] as const)
      expectBlocked(await run(c, m.calls, A + "/d", o), `3 failures recorded through two .create() children and a grandchild of one parent, then a request through the ${n}`);
    expectBlocked(await run((c1 as any).raw, m.calls, A + "/d", o), "child.raw on the same origin");
    expectReached(await run(parent, m.calls, origin("other") + "/x", o), "a different origin on the same family of clients");
  }
  // circuitBreaker configured through .create() defaults
  {
    const m = makeFetch(() => st(500));
    const parent = createFetch({ fetch: m.fetch });
    const d = { circuitBreaker: { threshold: 2, cooldown: 1_000_000 }, retry: false };
    const c1 = parent.create(d), c2 = parent.create(d);
    const A = origin("df");
    mustFailNormally(await run(c1, m.calls, A + "/a"), "failure via child 1 (breaker from create defaults)");
    mustFailNormally(await run(c2, m.calls, A + "/b"), "failure via child 2 (breaker from create defaults)");
    expectBlocked(await run(c1, m.calls, A + "/c"), "child 1 after two failures spread over two children created from the same parent");
    expectBlocked(await run(c2, m.calls, A + "/c"), "child 2 after two failures spread over two children created from the same parent");
  }
  // the default exported $fetch (global fetch is patchable)
  {
    const m = makeFetch(() => st(500));
    const real = globalThis.fetch;
    (globalThis as any).fetch = m.fetch;
    try {
      const A = origin("gl");
      const oo = { circuitBreaker: { threshold: 2, cooldown: 1_000_000 }, retry: false };
      mustFailNormally(await run(mod.$fetch, m.calls, A + "/a", oo), "$fetch failure 1");
      mustFailNormally(await run(mod.$fetch.raw, m.calls, A + "/b", oo), "$fetch.raw failure 2");
      expectBlocked(await run(mod.$fetch, m.calls, A + "/c", oo), "exported $fetch after two failures");
      expectBlocked(await run(mod.$fetch.raw, m.calls, A + "/c", oo), "exported $fetch.raw after two failures");
    } finally {
      (globalThis as any).fetch = real;
    }
  }
});
