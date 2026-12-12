import { load, finish, expectOk, expectRequiresErr, precondition } from "./lib.mjs";
const M = await load();
// object key `sev` differs from the CLI flag `--severity`
const mk = (ref, wrapDependee, wrapDependent) => {
  const sev = wrapDependee
    ? M.withDefault(M.option("--severity", M.string()), "low")
    : M.option("--severity", M.string());
  const dep = M.option("--out", M.string(), { dependsOn: { option: ref, value: "high", required: true } });
  return M.object({ sev, out: wrapDependent ? M.withDefault(dep, "dflt") : dep });
};
precondition(M, M.object({ sev: M.withDefault(M.option("--severity", M.string()), "low"), out: M.withDefault(M.option("--out", M.string()), "d") }), ["--severity", "x", "--out", "f"], "plain withDefault-wrapped object");
const probs = [];
for (const ref of ["sev", "--severity"]) {
  for (const wd of [false, true]) {
    for (const wt of [false, true]) {
      const tag = `ref=${ref} dependee${wd ? " withDefault" : ""} dependent${wt ? " withDefault" : ""}`;
      probs.push(expectOk(tag + " satisfied", M, mk(ref, wd, wt), ["--severity", "high", "--out", "f"], { out: "f" }));
      probs.push(expectRequiresErr(tag + " unsatisfied", M, mk(ref, wd, wt), ["--severity", "low", "--out", "f"], ["--severity", "high"]));
    }
  }
}
finish(probs);
