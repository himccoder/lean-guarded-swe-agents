import { main, object, optional, option, string, expectOk, expectFail, helpNames, fail } from "./lib.mjs";
await main(() => {
  // dependsOn.option names a key/flag that does not exist => unsatisfied
  for (const ref of ["nope", "--nope"]) {
    const req = () => object({
      mode: optional(option("--mode", string())),
      out: optional(option("--out", string(), { dependsOn: { option: ref, required: true } })),
    });
    expectFail(`required dependsOn on missing ${JSON.stringify(ref)}, --mode a --out f`, req(), ["--mode", "a", "--out", "f"], ["requires option"]);
    const soft = () => object({
      mode: optional(option("--mode", string())),
      out: optional(option("--out", string(), { dependsOn: { option: ref, value: "x" } })),
    });
    expectOk(`non-required dependsOn on missing ${JSON.stringify(ref)}, --out f still parses`, soft(), ["--out", "f"], (v) => v.out === "f" ? "" : `out=${JSON.stringify(v.out)}`);
    const names = helpNames(soft());
    if (names.includes("--out")) fail(`non-required dependsOn on missing ${JSON.stringify(ref)}: help lists --out (should be hidden); help options: ${JSON.stringify(names)}`);
    if (!names.includes("--mode")) fail(`help should still list --mode, got ${JSON.stringify(names)}`);
  }
});
