import { main, object, optional, withDefault, option, string, helpNames, suggestTexts, fail } from "./lib.mjs";
await main(() => {
  // implied: once the dependency IS satisfied the option is visible again
  const wraps = [["plain", (x) => x], ["optional", optional], ["withDefault", (x) => withDefault(x, "d")]];
  for (const [name, wrap] of wraps) {
    const mk = () => object({
      mode: optional(option("--mode", string())),
      out: wrap(option("--out", string(), { dependsOn: { option: "mode", value: "fast" } })),
    });
    const h = helpNames(mk(), ["--mode", "fast"]);
    if (!h.includes("--out")) fail(`[${name}] with --mode fast (dependency satisfied) help should list --out, got ${JSON.stringify(h)}`);
    const s = suggestTexts(mk(), ["--mode", "fast", "--"]);
    if (!s.includes("--out")) fail(`[${name}] with --mode fast (dependency satisfied) completion for "--" should offer --out, got ${JSON.stringify(s)}`);
    const h2 = helpNames(mk(), ["--mode", "slow"]);
    if (h2.includes("--out")) fail(`[${name}] with --mode slow (unsatisfied) help should hide --out, got ${JSON.stringify(h2)}`);
  }
});
