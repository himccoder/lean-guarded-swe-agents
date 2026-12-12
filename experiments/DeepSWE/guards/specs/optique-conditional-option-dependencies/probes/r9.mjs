import { load, finish, expectOk, precondition } from "./lib.mjs";
const M = await load();
const mk = (dep, wrap) => {
  const o = M.option("--out", M.string(), { dependsOn: dep });
  return M.object({ verbose: M.option("--verbose"), mode: M.optional(M.option("--mode", M.string())), out: wrap ? M.withDefault(o, "dflt") : o });
};
precondition(M, mk(undefined, false), ["--out", "f"], "plain object");
const probs = [];
for (const wrap of [false, true]) {
  const w = wrap ? " (dependent wrapped in withDefault)" : "";
  probs.push(expectOk("truthy dependency absent, not required" + w, M, mk({ option: "verbose" }, wrap), ["--out", "f"], { out: "f" }));
  probs.push(expectOk("explicit required:false, dependency absent" + w, M, mk({ option: "verbose", required: false }, wrap), ["--out", "f"], { out: "f" }));
  probs.push(expectOk("value dependency mismatched, not required" + w, M, mk({ option: "mode", value: "m1" }, wrap), ["--mode", "m2", "--out", "f"], { out: "f" }));
  probs.push(expectOk("value dependency absent, not required" + w, M, mk({ option: "mode", value: "m1" }, wrap), ["--out", "f"], { out: "f" }));
  probs.push(expectOk("anyOf unsatisfied, not required" + w, M, mk({ anyOf: [{ option: "verbose" }] }, wrap), ["--out", "f"], { out: "f" }));
}
finish(probs);
