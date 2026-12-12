import { load, finish, precondition, helpEntryNames } from "./lib.mjs";
const M = await load();
const mk = (wrapDependent, dep) => {
  const o = M.option("--out", M.string(), { dependsOn: dep });
  return M.object({
    verbose: M.option("--verbose"),
    mode: M.optional(M.option("--mode", M.string())),
    name: M.optional(M.option("--name", M.string())),
    out: wrapDependent ? M.withDefault(o, "dflt") : o,
  });
};
precondition(M, mk(false, undefined), ["--verbose", "--out", "f"], "plain object");
const probs = [];
const cases = [
  ["truthy dep", { option: "verbose" }, [], ["--verbose"]],
  ["value dep", { option: "mode", value: "m1" }, ["--mode", "m2"], ["--mode", "m1"]],
  ["flag-string dep", { option: "--verbose" }, [], ["--verbose"]],
];
for (const wrap of [false, true]) {
  for (const [label, dep, unsatArgs, satArgs] of cases) {
    const tag = `${label}${wrap ? " (dependent wrapped in withDefault)" : ""}`;
    try {
      const un = helpEntryNames(M, mk(wrap, dep), unsatArgs);
      if (un.includes("--out")) probs.push(`${tag}: help for args ${JSON.stringify(unsatArgs)} lists --out although its dependency is unsatisfied and not required`);
      if (!un.includes("--name") || !un.includes("--mode")) probs.push(`${tag}: help for args ${JSON.stringify(unsatArgs)} lost unrelated options (--name/--mode): ${JSON.stringify(un)}`);
      const sat = helpEntryNames(M, mk(wrap, dep), satArgs);
      if (!sat.includes("--out")) probs.push(`${tag}: help for args ${JSON.stringify(satArgs)} should list --out (dependency satisfied) but got ${JSON.stringify(sat)}`);
    } catch (e) { probs.push(`${tag}: getDocPage threw ${e.message}`); }
  }
}
finish(probs);
