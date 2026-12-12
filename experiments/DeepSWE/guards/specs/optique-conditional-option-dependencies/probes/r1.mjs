import { load, finish, expectOk, expectRequiresErr, precondition } from "./lib.mjs";
const M = await load();
const mk = (dep) => M.object({
  mode: M.option("--mode", M.string()),
  out: M.option("--out", M.string(), { dependsOn: dep }),
});
const dep = { option: "mode", value: "turbo7", required: true };
precondition(M, mk(undefined), ["--mode", "a", "--out", "f"], "plain object without dependsOn");
finish([
  expectOk("value equal", M, mk(dep), ["--mode", "turbo7", "--out", "f"], { out: "f" }),
  expectOk("value equal (order swapped)", M, mk(dep), ["--out", "f", "--mode", "turbo7"], { out: "f" }),
  expectRequiresErr("value differs", M, mk(dep), ["--mode", "other", "--out", "f"], ["--mode", "turbo7"]),
  expectRequiresErr("value differs, --opt=value form", M, mk(dep), ["--mode=other", "--out=f"], ["--mode", "turbo7"]),
]);
