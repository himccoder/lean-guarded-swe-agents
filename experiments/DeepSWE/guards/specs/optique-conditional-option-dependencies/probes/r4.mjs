import { load, finish, expectOk, expectRequiresErr, precondition, helpEntryNames } from "./lib.mjs";
const M = await load();
const mk = (ref, required) => M.object({
  verbose: M.option("--verbose"),
  out: M.option("--out", M.string(), { dependsOn: { option: ref, required } }),
});
precondition(M, mk(undefined, false), ["--verbose", "--out", "f"], "object without dependsOn target");
const probs = [];
for (const ref of ["nosuchkey", "--no-such-flag"]) {
  probs.push(expectRequiresErr(`missing ref ${ref}, required`, M, mk(ref, true), ["--verbose", "--out", "f"]));
  probs.push(expectOk(`missing ref ${ref}, not required: still parses`, M, mk(ref, false), ["--verbose", "--out", "f"], { out: "f" }));
  let names;
  try { names = helpEntryNames(M, mk(ref, false), []); } catch (e) { probs.push(`missing ref ${ref}: getDocPage threw ${e.message}`); continue; }
  if (names.includes("--out")) probs.push(`missing ref ${ref}, not required: --out should be hidden from help (unsatisfied dependency) but is listed`);
}
finish(probs);
