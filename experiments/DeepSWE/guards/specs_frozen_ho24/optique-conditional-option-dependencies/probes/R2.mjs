import { main, object, optional, option, string, bool, expectOk, expectFail } from "./lib.mjs";
await main(() => {
  const dep = { option: "verbose", required: true };
  // boolean-flag dependee
  const mkFlag = () => object({
    verbose: option("--verbose"),
    out: optional(option("--out", string(), { dependsOn: dep })),
  });
  expectOk("--verbose --out f (flag truthy)", mkFlag(), ["--verbose", "--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
  expectFail("--out f without --verbose (required, no value => truthy needed)", mkFlag(), ["--out", "f"], ["requires option", "--verbose"]);
  // value-bearing dependee with falsy explicit value
  const mkVal = () => object({
    verbose: optional(option("--verbose", bool)),
    out: optional(option("--out", string(), { dependsOn: dep })),
  });
  expectOk("--verbose true --out f", mkVal(), ["--verbose", "true", "--out", "f"]);
  expectFail("--verbose=false --out f (explicit falsy dependee, required)", mkVal(), ["--verbose=false", "--out", "f"], ["requires option", "--verbose"]);
  expectFail("--verbose false --out f (explicit falsy dependee, required)", mkVal(), ["--verbose", "false", "--out", "f"], ["requires option", "--verbose"]);
});
