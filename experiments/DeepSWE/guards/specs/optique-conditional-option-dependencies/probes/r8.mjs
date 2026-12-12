import { load, finish, precondition, suggestTexts } from "./lib.mjs";
const M = await load();
const mk = (wrapDependent, dep) => {
  const o = M.option("--outfile", M.string(), { dependsOn: dep });
  return M.object({
    verbose: M.option("--verbose"),
    mode: M.optional(M.option("--mode", M.string())),
    outfile: wrapDependent ? M.withDefault(o, "dflt") : o,
  });
};
precondition(M, mk(false, undefined), ["--verbose", "--outfile", "f"], "plain object");
const probs = [];
const cases = [
  ["truthy dep", { option: "verbose" }, ["--out"], ["--verbose", "--out"]],
  ["value dep", { option: "mode", value: "m1" }, ["--mode", "m2", "--out"], ["--mode", "m1", "--out"]],
];
for (const wrap of [false, true]) {
  for (const [label, dep, unsat, sat] of cases) {
    const tag = `${label}${wrap ? " (dependent wrapped in withDefault)" : ""}`;
    try {
      const un = suggestTexts(M, mk(wrap, dep), unsat);
      if (un.includes("--outfile")) probs.push(`${tag}: suggest(${JSON.stringify(unsat)}) offers --outfile although its dependency is unsatisfied and not required`);
      const st = suggestTexts(M, mk(wrap, dep), sat);
      if (!st.includes("--outfile")) probs.push(`${tag}: suggest(${JSON.stringify(sat)}) should offer --outfile (dependency satisfied) but got ${JSON.stringify(st)}`);
    } catch (e) { probs.push(`${tag}: suggest threw ${e.message}`); }
  }
}
finish(probs);
