import { main, object, optional, option, string, expectOk, expectFail } from "./lib.mjs";
await main(() => {
  // chain: a depends on b (required), b depends on c (required); each link independent.
  const mk = () => object({
    c: optional(option("--c", string())),
    b: optional(option("--b", string(), { dependsOn: { option: "c", required: true } })),
    a: optional(option("--a", string(), { dependsOn: { option: "b", required: true } })),
  });
  expectOk("--c 1 --b 1 --a 1 (whole chain satisfied)", mk(), ["--c", "1", "--b", "1", "--a", "1"]);
  expectOk("--c 1 --b 1 (a absent)", mk(), ["--c", "1", "--b", "1"]);
  expectFail("--b 1 --a 1 (b's own dependency on --c is unsatisfied)", mk(), ["--b", "1", "--a", "1"], ["requires option", "--c"]);
  expectFail("--c 1 --a 1 (a's dependency on --b is unsatisfied)", mk(), ["--c", "1", "--a", "1"], ["requires option", "--b"]);
  expectFail("--b 1 (b requires --c)", mk(), ["--b", "1"], ["requires option", "--c"]);
});
