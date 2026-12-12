import { main, object, optional, option, string, expectOk, expectFail } from "./lib.mjs";
await main(() => {
  const mkP = (dep) => () => object({
    mode: optional(option("--mode", string())),
    level: optional(option("--level", string())),
    out: optional(option("--out", string(), { dependsOn: { ...dep, required: true } })),
  });
  const A = { option: "mode", value: "fast" }, B = { option: "level", value: "hi" };
  // anyOf
  const any = mkP({ anyOf: [A, B] });
  expectOk("anyOf[mode=fast, level=hi]: --mode fast --out f", any(), ["--mode", "fast", "--out", "f"]);
  expectOk("anyOf[mode=fast, level=hi]: --level hi --out f", any(), ["--level", "hi", "--out", "f"]);
  expectOk("anyOf[mode=fast, level=hi]: both set --out f", any(), ["--mode", "fast", "--level", "hi", "--out", "f"]);
  expectFail("anyOf[mode=fast, level=hi]: --mode slow --level lo --out f", any(), ["--mode", "slow", "--level", "lo", "--out", "f"], ["requires option"]);
  expectFail("anyOf[mode=fast, level=hi]: --out f alone", any(), ["--out", "f"], ["requires option"]);
  // allOf
  const all = mkP({ allOf: [A, B] });
  expectOk("allOf[mode=fast, level=hi]: both satisfied", all(), ["--mode", "fast", "--level", "hi", "--out", "f"]);
  expectFail("allOf[mode=fast, level=hi]: only mode satisfied", all(), ["--mode", "fast", "--out", "f"], ["requires option"]);
  expectFail("allOf[mode=fast, level=hi]: only level satisfied", all(), ["--level", "hi", "--out", "f"], ["requires option"]);
  // empty arrays
  expectOk("allOf: [] is satisfied (required, --out f alone)", mkP({ allOf: [] })(), ["--out", "f"]);
  expectFail("anyOf: [] is unsatisfied (required, --mode fast --out f)", mkP({ anyOf: [] })(), ["--mode", "fast", "--out", "f"], ["requires option"]);
  // truthy (no value) members
  const anyT = mkP({ anyOf: [{ option: "mode" }, { option: "level" }] });
  expectOk("anyOf[mode, level] truthy: --level x --out f", anyT(), ["--level", "x", "--out", "f"]);
  expectFail("anyOf[mode, level] truthy: --out f alone", anyT(), ["--out", "f"], ["requires option"]);
});
