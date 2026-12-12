import { main, P, object, optional, option, string, bool, expectOk, expectFail, fail, helpNames } from "./lib.mjs";
await main(() => {
  for (const n of ["requiredWhen", "optionalWhen", "conditionalOption"]) {
    if (typeof P[n] !== "function") fail(`@optique/core/primitives (src/primitives.ts) does not export function ${n}`);
  }
  if (typeof P.requiredWhen !== "function") return;
  const rw = P.requiredWhen;
  const mk = (cond, vp) => () => object({
    mode: optional(option("--mode", string())),
    level: optional(option("--level", string())),
    out: optional(vp === undefined ? rw(cond, "--out") : rw(cond, "--out", vp)),
  });
  // string condition: dependee must be truthy
  expectOk("requiredWhen('mode', '--out', string()): --mode a --out f", mk("mode", string())(), ["--mode", "a", "--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
  expectFail("requiredWhen('mode', '--out', string()): --out f without --mode", mk("mode", string())(), ["--out", "f"], ["requires option", "--mode"]);
  expectFail("requiredWhen('--mode', ...) flag-string condition: --out f without --mode", mk("--mode", string())(), ["--out", "f"], ["requires option", "--mode"]);
  // object condition with value
  const oc = mk({ option: "mode", value: "fast" }, string());
  expectOk("requiredWhen({option:'mode',value:'fast'}): --mode fast --out f", oc(), ["--mode", "fast", "--out", "f"]);
  expectFail("requiredWhen({option:'mode',value:'fast'}): --mode slow --out f", oc(), ["--mode", "slow", "--out", "f"], ["requires option", "--mode", "fast"]);
  // anyOf / allOf conditions
  const ac = mk({ anyOf: [{ option: "mode", value: "fast" }, { option: "level", value: "hi" }] }, string());
  expectOk("requiredWhen({anyOf:[mode=fast,level=hi]}): --level hi --out f", ac(), ["--level", "hi", "--out", "f"]);
  expectFail("requiredWhen({anyOf:[mode=fast,level=hi]}): --out f alone", ac(), ["--out", "f"], ["requires option"]);
  const al = mk({ allOf: [{ option: "mode", value: "fast" }, { option: "level", value: "hi" }] }, string());
  expectOk("requiredWhen({allOf:[...]}): both satisfied", al(), ["--mode", "fast", "--level", "hi", "--out", "f"]);
  expectFail("requiredWhen({allOf:[...]}): only mode", al(), ["--mode", "fast", "--out", "f"], ["requires option"]);
  // no value parser => boolean flag
  const bf = mk("mode")();
  expectOk("requiredWhen('mode','--out') (boolean flag): --mode a --out", bf, ["--mode", "a", "--out"], (v) => v.out === true ? "" : `out=${JSON.stringify(v.out)}`);
  expectFail("requiredWhen('mode','--out') (boolean flag): --out without --mode", mk("mode")(), ["--out"], ["requires option", "--mode"]);
  // condition may be a full dependsOn config (required:false => hidden, parse OK)
  const soft = mk({ option: "mode", value: "fast", required: false }, string());
  expectOk("requiredWhen with explicit required:false config: --out f parses", soft(), ["--out", "f"]);
});
