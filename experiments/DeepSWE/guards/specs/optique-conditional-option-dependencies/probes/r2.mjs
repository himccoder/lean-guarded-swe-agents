import { load, finish, expectOk, expectRequiresErr, precondition } from "./lib.mjs";
const M = await load();
const mkFlag = () => M.object({
  verbose: M.option("--verbose"),
  out: M.option("--out", M.string(), { dependsOn: { option: "verbose", required: true } }),
});
const mkStr = () => M.object({
  name: M.optional(M.option("--name", M.string())),
  out: M.option("--out", M.string(), { dependsOn: { option: "name", required: true } }),
});
const mkFlagOnly = () => M.object({ verbose: M.option("--verbose"), out: M.option("--out", M.string()) });
precondition(M, mkFlagOnly(), ["--verbose", "--out", "f"], "plain object without dependsOn");
finish([
  expectOk("boolean flag present is truthy", M, mkFlag(), ["--verbose", "--out", "f"], { out: "f" }),
  expectRequiresErr("boolean flag absent is falsy", M, mkFlag(), ["--out", "f"], ["--verbose"]),
  expectOk("non-empty string value is truthy", M, mkStr(), ["--name", "abc", "--out", "f"], { out: "f" }),
  expectRequiresErr("dependee absent", M, mkStr(), ["--out", "f"], ["--name"]),
]);
