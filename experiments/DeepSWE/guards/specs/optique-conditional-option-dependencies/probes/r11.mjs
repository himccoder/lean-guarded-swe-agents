import { load, finish, expectOk, expectRequiresErr, precondition } from "./lib.mjs";
const M = await load();
const mk = (bRequired) => M.object({
  c: M.option("--cc"),
  b: M.optional(M.option("--bb", M.string(), { dependsOn: { option: "c", required: bRequired } })),
  a: M.option("--aa", M.string(), { dependsOn: { option: "b", required: true } }),
});
precondition(M, M.object({ c: M.option("--cc"), b: M.optional(M.option("--bb", M.string())), a: M.option("--aa", M.string()) }), ["--bb", "x", "--aa", "y"], "plain chain object");
finish([
  expectOk("A<-B satisfied, C<-nothing", M, mk(false), ["--cc", "--bb", "x", "--aa", "y"], { a: "y", b: "x" }),
  expectRequiresErr("A requires B, B absent", M, mk(false), ["--aa", "y"], ["--bb"]),
  expectRequiresErr("A requires B, B absent (C present)", M, mk(false), ["--cc", "--aa", "y"], ["--bb"]),
  // B's own link (C) is unsatisfied but not required; A's link (B truthy) is evaluated independently
  expectOk("each link independent: B supplied without C, A uses B", M, mk(false), ["--bb", "x", "--aa", "y"], { a: "y", b: "x" }),
  expectRequiresErr("B requires C, C absent", M, mk(true), ["--bb", "x", "--aa", "y"], ["--cc"]),
]);
