import { main, object, optional, withDefault, option, string, helpNames, suggestTexts, fail } from "./lib.mjs";
await main(() => {
  const wraps = [["plain", (x) => x], ["optional", optional], ["withDefault", (x) => withDefault(x, "d")]];
  for (const [name, wrap] of wraps) {
    for (const [dname, dep] of [
      ["value", { option: "mode", value: "fast" }],
      ["truthy", { option: "mode" }],
      ["flag-string", { option: "--mode", value: "fast" }],
    ]) {
      const mk = () => object({
        mode: optional(option("--mode", string())),
        out: wrap(option("--out", string(), { dependsOn: dep })),
      });
      const tag = `[${name}/${dname}]`;
      const h = helpNames(mk());
      if (h.includes("--out")) fail(`${tag} unsatisfied, not required: help must hide --out but lists ${JSON.stringify(h)}`);
      if (!h.includes("--mode")) fail(`${tag} help must still list --mode, got ${JSON.stringify(h)}`);
      const s = suggestTexts(mk(), ["--"]);
      if (s.includes("--out")) fail(`${tag} unsatisfied, not required: completion for "--" must hide --out but gave ${JSON.stringify(s)}`);
      if (!s.includes("--mode")) fail(`${tag} completion for "--" must still offer --mode, got ${JSON.stringify(s)}`);
    }
  }
});
