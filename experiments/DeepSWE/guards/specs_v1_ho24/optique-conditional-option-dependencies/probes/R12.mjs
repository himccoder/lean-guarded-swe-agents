import { main, object, optional, withDefault, option, string, V, expectOk, expectFail, fail, helpNames, suggestTexts, run } from "./lib.mjs";
await main(() => {
  // existing behavior for options WITHOUT dependsOn must be unchanged
  const mk = () => object({
    mode: optional(option("--mode", string())),
    out: optional(option("--out", string())),
    name: option("--name", string()),
    n: withDefault(option("--n", V.integer()), 3),
    v: option("-v", "--verbose"),
  });
  expectOk("--name a --mode m --out o -v --n 5", mk(), ["--name", "a", "--mode", "m", "--out", "o", "-v", "--n", "5"], (x) => (x.name === "a" && x.mode === "m" && x.out === "o" && x.v === true && x.n === 5) ? "" : `value=${JSON.stringify(x)}`);
  expectOk("--name a only (defaults)", mk(), ["--name", "a"], (x) => (x.mode === undefined && x.out === undefined && x.v === false && x.n === 3) ? "" : `value=${JSON.stringify(x)}`);
  expectFail("missing required --name", mk(), []);
  expectFail("duplicate --out", mk(), ["--name", "a", "--out", "x", "--out", "y"], ["cannot be used multiple times"]);
  const h = helpNames(mk());
  for (const n of ["--mode", "--out", "--name", "--n", "-v"]) if (!h.includes(n)) fail(`help without dependsOn should list ${n}, got ${JSON.stringify(h)}`);
  const s = suggestTexts(mk(), ["--"]);
  for (const n of ["--mode", "--out", "--name", "--n", "--verbose"]) if (!s.includes(n)) fail(`completion for "--" without dependsOn should offer ${n}, got ${JSON.stringify(s)}`);
  // explicit hidden option still hidden and still parses
  const hid = object({ a: option("--a", string()), h: optional(option("--h", string(), { hidden: true })) });
  if (helpNames(hid).includes("--h")) fail("option with {hidden: true} must stay hidden in help");
  expectOk("hidden:true option --h still parses", hid, ["--a", "1", "--h", "2"], (x) => x.h === "2" ? "" : `h=${x.h}`);
  // dependsOn: undefined / no dependsOn key behaves as plain
  const pl = object({ o: option("--o", string(), { dependsOn: undefined }) });
  expectOk("{dependsOn: undefined} behaves as plain option", pl, ["--o", "x"]);
  if (!helpNames(pl).includes("--o")) fail("{dependsOn: undefined} option must be listed in help");
});
