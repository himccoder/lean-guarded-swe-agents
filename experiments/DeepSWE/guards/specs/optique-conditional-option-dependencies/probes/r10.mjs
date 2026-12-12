import { load, finish, expectOk, expectRequiresErr, precondition, boolParser } from "./lib.mjs";
const M = await load();
const mkInt = () => M.object({
  level: M.option("--level", M.integer()),
  out: M.option("--out", M.string(), { dependsOn: { option: "level", required: true } }),
});
const mkBool = (ref) => M.object({
  feat: M.option("--feat", boolParser()),
  out: M.option("--out", M.string(), { dependsOn: { option: ref, required: true } }),
});
precondition(M, M.object({ level: M.option("--level", M.integer()), out: M.option("--out", M.string()) }), ["--level=0", "--out", "f"], "plain object");
finish([
  expectOk("--level=1 is truthy", M, mkInt(), ["--level=1", "--out", "f"], { out: "f" }),
  expectRequiresErr("--level=0 is falsy", M, mkInt(), ["--level=0", "--out", "f"], ["--level"]),
  expectRequiresErr("--level 0 is falsy (separate token)", M, mkInt(), ["--level", "0", "--out", "f"], ["--level"]),
  expectOk("--feat=true", M, mkBool("feat"), ["--feat=true", "--out", "f"], { out: "f" }),
  expectRequiresErr("--feat=false is falsy", M, mkBool("feat"), ["--feat=false", "--out", "f"], ["--feat"]),
  expectRequiresErr("--feat=false is falsy (flag-string reference)", M, mkBool("--feat"), ["--feat=false", "--out", "f"], ["--feat"]),
  expectRequiresErr("--feat=false is falsy (dependent first)", M, mkBool("feat"), ["--out", "f", "--feat=false"], ["--feat"]),
]);
