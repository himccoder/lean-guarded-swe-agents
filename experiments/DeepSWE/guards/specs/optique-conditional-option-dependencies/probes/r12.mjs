import { load, finish, expectOk, expectRequiresErr, precondition, helpEntryNames } from "./lib.mjs";
const M = await load();
const base = (out) => M.object({ verbose: M.option("--verbose"), mode: M.optional(M.option("--mode", M.string())), out });
precondition(M, base(M.option("--out", M.string())), ["--out", "f"], "plain object");
const probs = [];
const t = (f) => { try { return f(); } catch (e) { probs.push("helper threw: " + e.message); return null; } };
// requiredWhen: string condition, object condition, anyOf condition, full dependsOn
const rw = t(() => M.requiredWhen("verbose", "--out", M.string()));
if (rw) {
  probs.push(expectOk("requiredWhen(string) satisfied", M, base(rw), ["--verbose", "--out", "f"], { out: "f" }));
  probs.push(expectRequiresErr("requiredWhen(string) unsatisfied", M, base(rw), ["--out", "f"], ["--verbose"]));
}
const rwo = t(() => M.requiredWhen({ option: "mode", value: "m1" }, "--out", M.string()));
if (rwo) {
  probs.push(expectOk("requiredWhen(object) satisfied", M, base(rwo), ["--mode", "m1", "--out", "f"], { out: "f" }));
  probs.push(expectRequiresErr("requiredWhen(object) unsatisfied", M, base(rwo), ["--mode", "m2", "--out", "f"], ["--mode", "m1"]));
}
const rwa = t(() => M.requiredWhen({ anyOf: [{ option: "verbose" }, { option: "mode", value: "m1" }] }, "--out", M.string()));
if (rwa) {
  probs.push(expectOk("requiredWhen(anyOf) satisfied", M, base(rwa), ["--mode", "m1", "--out", "f"], { out: "f" }));
  probs.push(expectRequiresErr("requiredWhen(anyOf) unsatisfied", M, base(rwa), ["--out", "f"]));
}
const rwf = t(() => M.requiredWhen("verbose", "--force"));
if (rwf) {
  const mkf = () => M.object({ verbose: M.option("--verbose"), force: rwf });
  probs.push(expectOk("requiredWhen without value parser, satisfied", M, mkf(), ["--verbose", "--force"], { force: true }));
  probs.push(expectRequiresErr("requiredWhen without value parser, unsatisfied", M, mkf(), ["--force"], ["--verbose"]));
}
// optionalWhen: never an error; hidden when unsatisfied
const ow = t(() => M.optionalWhen("verbose", "--out", M.string()));
if (ow) {
  probs.push(expectOk("optionalWhen unsatisfied still parses", M, base(ow), ["--out", "f"], { out: "f" }));
  probs.push(expectOk("optionalWhen satisfied", M, base(ow), ["--verbose", "--out", "f"], { out: "f" }));
  t(() => { if (helpEntryNames(M, base(ow), []).includes("--out")) probs.push("optionalWhen unsatisfied: --out should be hidden from help but is listed"); });
}
// conditionalOption: required comes only from a full dependsOn config
const co = t(() => M.conditionalOption({ option: "verbose", required: true }, "--out", M.string()));
if (co) {
  probs.push(expectOk("conditionalOption(full dependsOn) satisfied", M, base(co), ["--verbose", "--out", "f"], { out: "f" }));
  probs.push(expectRequiresErr("conditionalOption(full dependsOn, required:true) unsatisfied", M, base(co), ["--out", "f"], ["--verbose"]));
}
const co2 = t(() => M.conditionalOption("verbose", "--out", M.string()));
if (co2) {
  probs.push(expectOk("conditionalOption(string) unsatisfied, not required", M, base(co2), ["--out", "f"], { out: "f" }));
  probs.push(expectOk("conditionalOption(string) satisfied", M, base(co2), ["--verbose", "--out", "f"], { out: "f" }));
}
// requiredWhen with a full dependsOn config (required given directly)
const rwd = t(() => M.requiredWhen({ option: "verbose", required: true }, "--out", M.string()));
if (rwd) probs.push(expectRequiresErr("requiredWhen(full dependsOn) unsatisfied", M, base(rwd), ["--out", "f"], ["--verbose"]));
finish(probs);
