import { main, P, object, optional, option, string, expectOk, expectFail, fail, helpNames } from "./lib.mjs";
await main(() => {
  for (const n of ["optionalWhen", "conditionalOption"]) {
    if (typeof P[n] !== "function") { fail(`@optique/core/primitives does not export function ${n}`); }
  }
  const mkWith = (fn, cond, vp = string()) => () => object({
    mode: optional(option("--mode", string())),
    out: optional(fn(cond, "--out", vp)),
  });
  if (typeof P.optionalWhen === "function") {
    for (const cond of ["mode", { option: "mode", value: "fast" }]) {
      const mk = mkWith(P.optionalWhen, cond);
      const t = `optionalWhen(${JSON.stringify(cond)}, "--out", string())`;
      expectOk(`${t}: --out f without satisfying dependency parses`, mk(), ["--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
      const names = helpNames(mk());
      if (names.includes("--out")) fail(`${t}: dependency unsatisfied and not required, help must hide --out; got ${JSON.stringify(names)}`);
    }
    // condition given as full dependsOn config with required:true
    const mk = mkWith(P.optionalWhen, { option: "mode", value: "fast", required: true });
    expectFail("optionalWhen({option:'mode',value:'fast',required:true}): --out f without mode", mk(), ["--out", "f"], ["requires option", "--mode", "fast"]);
  }
  if (typeof P.conditionalOption === "function") {
    for (const cond of ["mode", { option: "mode", value: "fast" }]) {
      const mk = mkWith(P.conditionalOption, cond);
      const t = `conditionalOption(${JSON.stringify(cond)}, "--out", string())`;
      expectOk(`${t}: --out f parses when dependency unsatisfied (not required)`, mk(), ["--out", "f"]);
      const names = helpNames(mk());
      if (names.includes("--out")) fail(`${t}: help must hide --out while dependency unsatisfied; got ${JSON.stringify(names)}`);
    }
    const mk = mkWith(P.conditionalOption, { option: "mode", value: "fast", required: true });
    expectFail("conditionalOption({option:'mode',value:'fast',required:true}): --out f without mode", mk(), ["--out", "f"], ["requires option", "--mode", "fast"]);
    expectOk("conditionalOption({option:'mode',value:'fast',required:true}): --mode fast --out f", mk(), ["--mode", "fast", "--out", "f"]);
  }
});
