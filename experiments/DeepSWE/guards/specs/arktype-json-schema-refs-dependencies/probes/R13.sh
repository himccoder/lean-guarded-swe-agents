source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { build, jsonSchemaToType, errorMessage, fail1 } from "/guard/probes/h.mts"
const O = (extra: object) => ({ type: "object", ...extra })
const kw: object[] = [
	{ properties: { a: { type: "string" } } },
	{ properties: { a: { type: "string" } }, required: ["a"] },
	{ patternProperties: { "^x": { type: "number" } } },
	{ additionalProperties: false },
	{ additionalProperties: { type: "number" } },
	{ maxProperties: 1 }, { minProperties: 1 },
	{ propertyNames: { type: "string", maxLength: 2 } },
	{ dependentRequired: { a: ["b"] } },
	{ dependencies: { a: ["b"] } },
	{ dependentSchemas: { a: { type: "object", properties: { b: { type: "number" } }, required: ["b"] } } }
]
const samples: unknown[] = [{}, { a: "x" }, { a: 1 }, { a: "x", b: 1 }, { a: 1, b: 2 }, { x1: 1 }, { x1: "s" }, { ab: 1 }, { abc: 1 }, "str", 5, null, true, [], [1]]
const out: string[] = []
for (const k of kw) {
	const explicit = build(O(k), "explicit-object form")
	let implicit: any
	const err = errorMessage(() => { implicit = jsonSchemaToType(k as never) })
	if (err !== undefined) { out.push(`schema without 'type' ${JSON.stringify(k)} was rejected: ${err.split("\n")[0].slice(0, 160)}`); continue }
	for (const s of samples) {
		let a: any, b: any
		try { a = explicit.allows(s); b = implicit.allows(s) } catch (e: any) { out.push(`validation threw for ${JSON.stringify(k)} on ${JSON.stringify(s)}: ${String(e.message).split("\n")[0].slice(0, 120)}`); break }
		if (a !== b) { out.push(`schema ${JSON.stringify(k)} without 'type' should behave like type:"object", but ${JSON.stringify(s)} is ${b ? "accepted" : "rejected"} (with type:"object": ${a ? "accepted" : "rejected"})`); break }
	}
}
// then/else without explicit type
const cond = { type: "object", properties: { k: { type: "string" } },
	if: { properties: { k: { const: "a" } }, required: ["k"] },
	then: { properties: { x: { type: "number" } }, required: ["x"] },
	else: { properties: { y: { type: "number" } }, required: ["y"] } }
const err = errorMessage(() => jsonSchemaToType(cond as never))
if (err !== undefined) out.push(`if/then/else whose subschemas have properties/required but no type was rejected: ${err.split("\n")[0].slice(0, 200)}`)
else {
	const t = jsonSchemaToType(cond as never)
	const cases: [unknown, boolean][] = [[{ k: "a", x: 1 }, true], [{ k: "a" }, false], [{ k: "b", y: 1 }, true], [{ k: "b" }, false], [{}, false]]
	for (const [d, e] of cases) if (t.allows(d) !== e) { out.push(`typeless then/else: ${JSON.stringify(d)} expected ${e ? "accepted" : "rejected"}`); break }
}
if (out.length) fail1(out.slice(0, 5).join("\n"))
process.exit(0)
TS
runts "$f"
