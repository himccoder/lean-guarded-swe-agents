import { main, object, optional, withDefault, option, string, expectOk, expectFail } from "./lib.mjs";
await main(() => {
  // hidden (unsatisfied, not required) options still parse when explicitly given
  const wraps = [["plain", (x) => x], ["optional", optional], ["withDefault", (x) => withDefault(x, "d")]];
  for (const [name, wrap] of wraps) {
    for (const dep of [{ option: "mode", value: "fast" }, { option: "mode" }, { option: "mode", value: "fast", required: false }]) {
      const mk = () => object({
        mode: optional(option("--mode", string())),
        out: wrap(option("--out", string(), { dependsOn: dep })),
      });
      const t = `[${name}] ${JSON.stringify(dep)}`;
      expectOk(`${t}: --out f (dependee absent)`, mk(), ["--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
      expectOk(`${t}: --mode slow --out f`, mk(), ["--mode", "slow", "--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
      expectOk(`${t}: --out f --mode slow (reversed order)`, mk(), ["--out", "f", "--mode", "slow"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
    }
  }
});
