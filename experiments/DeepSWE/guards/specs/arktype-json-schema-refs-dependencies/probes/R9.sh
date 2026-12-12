source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { jsonSchemaToType, errorMessage, fail1 } from "/guard/probes/h.mts"
const out: string[] = []
const cases: [string, any][] = [
	["NonExistentDef", { $defs: { Foo: { type: "string" } }, $ref: "#/$defs/NonExistentDef" }],
	["Missing2", { $defs: { Foo: { type: "string" } }, type: "object", properties: { p: { $ref: "#/$defs/Missing2" } } }],
	["NoDefsAtAll", { type: "array", items: { $ref: "#/$defs/NoDefsAtAll" } }]
]
for (const [name, schema] of cases) {
	const want = `Unable to resolve $ref "#/$defs/${name}" from root $defs`
	let msg = errorMessage(() => jsonSchemaToType(schema))
	if (msg === undefined) {
		const t = jsonSchemaToType(schema)
		msg = errorMessage(() => { t.allows({ p: "s" }); t.allows({}); t.allows(["a"]); t.allows("s"); t.assert({ p: "s" }) })
	}
	if (msg === undefined) out.push(`$ref to missing def ${name}: no error was thrown when parsing/validating`)
	else if (!msg.includes(want)) out.push(`$ref to missing def ${name}: error did not contain '${want}'; got: ${msg.split("\n")[0].slice(0, 200)}`)
}
if (out.length) fail1(out.slice(0, 5).join("\n"))
process.exit(0)
TS
runts "$f"
