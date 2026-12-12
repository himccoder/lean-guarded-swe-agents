import { main, object, optional, withDefault, option, string, expectOk, expectFail, helpNames, fail } from "./lib.mjs";
await main(() => {
  // object key ("modeKey") differs from the CLI flag ("--mode"); dependsOn uses the flag string.
  for (const [name, wrap] of [["plain", (x) => x], ["optional", optional], ["withDefault", (x) => withDefault(x, "dflt")]]) {
    const mk = () => object({
      modeKey: optional(option("--mode", string())),
      out: wrap(option("--out", string(), { dependsOn: { option: "--mode", value: "fast", required: true } })),
    });
    expectOk(`[${name}] dependsOn "--mode" (flag string), --mode fast --out f`, mk(), ["--mode", "fast", "--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
    expectFail(`[${name}] dependsOn "--mode" (flag string), --mode slow --out f`, mk(), ["--mode", "slow", "--out", "f"], ["requires option", "--mode", "fast"]);
    expectFail(`[${name}] dependsOn "--mode" (flag string), --out f only`, mk(), ["--out", "f"], ["requires option", "--mode"]);
  }
});
