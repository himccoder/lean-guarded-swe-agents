import { load, finish, expectOk, expectRequiresErr, precondition, helpEntryNames } from "./lib.mjs";
const M = await load();
const mk = (dep) => M.object({
  a: M.option("--aa"),
  out: M.option("--out", M.string(), { dependsOn: dep }),
});
precondition(M, mk({}), ["--aa", "--out", "f"], "plain object");
const probs = [
  expectOk("empty allOf is satisfied (required)", M, mk({ allOf: [], required: true }), ["--out", "f"], { out: "f" }),
  expectRequiresErr("empty anyOf is unsatisfied (required)", M, mk({ anyOf: [], required: true }), ["--out", "f"]),
];
try {
  if (!helpEntryNames(M, mk({ allOf: [] }), []).includes("--out")) probs.push("empty allOf is satisfied, so --out (not required) should be listed in help, but it is hidden");
  if (helpEntryNames(M, mk({ anyOf: [] }), []).includes("--out")) probs.push("empty anyOf is unsatisfied, so --out (not required) should be hidden from help, but it is listed");
} catch (e) { probs.push("getDocPage threw " + e.message); }
finish(probs);
