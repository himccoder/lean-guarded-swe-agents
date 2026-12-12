import { load, violated, finish, expectOk, expectRequiresErr } from "./lib.mjs";
const M = await load();
const miss = ["requiredWhen", "optionalWhen", "conditionalOption"].filter((n) => typeof M[n] !== "function");
if (miss.length) violated(`@optique/core/primitives does not export ${miss.join(", ")}`);
const mk = () => M.object({
  verbose: M.option("--verbose"),
  out: M.option("--out", M.string(), { dependsOn: { option: "verbose", required: true } }),
});
let r;
try { r = M.parse(mk(), ["--verbose", "--out", "f"]); } catch (e) { violated("option(..., {dependsOn}) with object() threw: " + e.message); }
finish([
  expectOk("simple dependsOn", M, mk(), ["--verbose", "--out", "f"], { verbose: true, out: "f" }),
  expectRequiresErr("simple dependsOn", M, mk(), ["--out", "f"], ["--verbose"]),
  (() => { try { const p = M.requiredWhen("verbose", "--x", M.string()); return p && typeof p.parse === "function" ? null : "requiredWhen did not return a parser"; } catch (e) { return "requiredWhen('verbose','--x',string()) threw: " + e.message; } })(),
]);
