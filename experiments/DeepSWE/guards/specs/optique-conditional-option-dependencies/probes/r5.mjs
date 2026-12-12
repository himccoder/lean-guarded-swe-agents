import { load, finish, expectOk, expectRequiresErr, precondition } from "./lib.mjs";
const M = await load();
const mk = (dep) => M.object({
  a: M.option("--aa"), b: M.option("--bb"), mode: M.optional(M.option("--mode", M.string())),
  out: M.option("--out", M.string(), { dependsOn: { ...dep, required: true } }),
});
precondition(M, mk({}), ["--aa", "--out", "f"], "plain object");
const all = { allOf: [{ option: "a" }, { option: "b" }] };
const any = { anyOf: [{ option: "a" }, { option: "b" }] };
const anyV = { anyOf: [{ option: "mode", value: "m1" }, { option: "mode", value: "m2" }] };
const allV = { allOf: [{ option: "a" }, { option: "mode", value: "m1" }] };
finish([
  expectOk("allOf both", M, mk(all), ["--aa", "--bb", "--out", "f"], { out: "f" }),
  expectRequiresErr("allOf only first", M, mk(all), ["--aa", "--out", "f"]),
  expectRequiresErr("allOf only second", M, mk(all), ["--bb", "--out", "f"]),
  expectRequiresErr("allOf none", M, mk(all), ["--out", "f"]),
  expectOk("anyOf first", M, mk(any), ["--aa", "--out", "f"], { out: "f" }),
  expectOk("anyOf second", M, mk(any), ["--bb", "--out", "f"], { out: "f" }),
  expectOk("anyOf both", M, mk(any), ["--aa", "--bb", "--out", "f"], { out: "f" }),
  expectRequiresErr("anyOf none", M, mk(any), ["--out", "f"]),
  expectOk("anyOf with values (second)", M, mk(anyV), ["--mode", "m2", "--out", "f"], { out: "f" }),
  expectRequiresErr("anyOf with values (no match)", M, mk(anyV), ["--mode", "m3", "--out", "f"]),
  expectOk("allOf mixed truthy+value", M, mk(allV), ["--aa", "--mode", "m1", "--out", "f"], { out: "f" }),
  expectRequiresErr("allOf mixed, value wrong", M, mk(allV), ["--aa", "--mode", "m9", "--out", "f"]),
  expectRequiresErr("allOf mixed, truthy missing", M, mk(allV), ["--mode", "m1", "--out", "f"]),
]);
