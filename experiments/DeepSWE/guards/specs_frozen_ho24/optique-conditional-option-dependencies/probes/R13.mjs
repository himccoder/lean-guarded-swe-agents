import { main, object, optional, withDefault, option, string, expectOk, expectFail, run, fail } from "./lib.mjs";
await main(() => {
  // dependee state undefined / wrapped must not crash dependency evaluation
  const dep = { option: "mode", value: "fast", required: true };
  const variants = {
    "dependee plain required option, absent": () => object({ mode: option("--mode", string()), out: optional(option("--out", string(), { dependsOn: dep })) }),
    "dependee optional, absent": () => object({ mode: optional(option("--mode", string())), out: optional(option("--out", string(), { dependsOn: dep })) }),
    "dependee withDefault, absent": () => object({ mode: withDefault(option("--mode", string()), "slow"), out: optional(option("--out", string(), { dependsOn: dep })) }),
    "dependee bool flag, absent": () => object({ mode: option("--mode"), out: optional(option("--out", string(), { dependsOn: { option: "mode", required: true } })) }),
  };
  for (const [name, mk] of Object.entries(variants)) {
    const r = run(mk(), []);
    if (r.crashed) fail(`${name}: parsing [] crashed internally: ${r.error}`);
    else if (name !== "dependee plain required option, absent") {
      if (!r.ok) fail(`${name}: parsing [] (neither option given) should succeed, got: ${r.error}`);
      else if (r.value.out !== undefined) fail(`${name}: out should be undefined, got ${JSON.stringify(r.value.out)}`);
    }
    const r2 = run(mk(), ["--out", "f"]);
    if (r2.crashed) fail(`${name}: parsing ["--out","f"] crashed internally: ${r2.error}`);
  }
  // dependee wrapped in withDefault whose default equals the required value, dependent absent: must not error
  const r3 = run(object({ mode: withDefault(option("--mode", string()), "fast"), out: optional(option("--out", string(), { dependsOn: dep })) }), []);
  if (!r3.ok) fail(`dependee withDefault("fast"), dependent --out absent: should succeed, got: ${r3.error}`);
});
