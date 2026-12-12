import { main, object, optional, option, string, expectOk, expectFail } from "./lib.mjs";
await main(() => {
  const dep = { option: "mode", value: "fast", required: true };
  const mk = () => object({
    mode: optional(option("--mode", string())),
    out: optional(option("--out", string(), { dependsOn: dep })),
  });
  expectOk("--mode fast --out f (value equals)", mk(), ["--mode", "fast", "--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
  expectFail("--mode slow --out f (value differs, required)", mk(), ["--mode", "slow", "--out", "f"], ["requires option", "--mode", "fast"]);
  expectFail("--out f without --mode (required)", mk(), ["--out", "f"], ["requires option", "--mode", "fast"]);
  expectOk("no --out and no --mode", mk(), [], (v) => v.out === undefined ? "" : `out=${JSON.stringify(v.out)}`);
});
