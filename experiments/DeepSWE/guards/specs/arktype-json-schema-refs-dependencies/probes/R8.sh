source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { jsonSchemaToType, errorMessage, fail1 } from "/guard/probes/h.mts"
const want = "Only local $ref values of the form #/$defs/<name> are supported"
const bad = ["#/definitions/Foo", "https://example.com/schema.json#/$defs/Foo", "other.json", "Foo"]
const out: string[] = []
for (const ref of bad) {
	const schema = { $defs: { Foo: { type: "string" } }, type: "object", properties: { x: { $ref: ref } } }
	let msg = errorMessage(() => jsonSchemaToType(schema as never))
	if (msg === undefined) {
		// resolution may be deferred to validation time
		const t = jsonSchemaToType(schema as never)
		msg = errorMessage(() => { t.allows({ x: "s" }); t.allows({}); t.assert({ x: "s" }) })
	}
	if (msg === undefined) out.push(`$ref ${JSON.stringify(ref)}: no error was thrown when parsing/validating`)
	else if (!msg.includes(want)) out.push(`$ref ${JSON.stringify(ref)}: error did not contain "${want}"; got: ${msg.split("\n")[0].slice(0, 200)}`)
}
if (out.length) fail1(out.slice(0, 5).join("\n"))
process.exit(0)
TS
runts "$f"
