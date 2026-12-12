source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { jsonSchemaToType, fail1 } from "/guard/probes/h.mts"
const msgs: string[] = []
const tryCase = (name: string, schema: any, cases: [unknown, boolean][]) => {
	let t: any
	try { t = jsonSchemaToType(schema) } catch (e: any) {
		msgs.push(`${name}: jsonSchemaToType(${JSON.stringify(schema)}) threw: ${String(e?.message ?? e).split("\n")[0].slice(0, 200)}`)
		return
	}
	for (const [d, exp] of cases) {
		let got: any
		try { got = t.allows(d) } catch (e: any) { msgs.push(`${name}: validating ${JSON.stringify(d)} threw: ${String(e?.message).split("\n")[0].slice(0,200)}`); return }
		if (got !== exp) { msgs.push(`${name}: ${JSON.stringify(d)} expected ${exp ? "accepted" : "rejected"} by ${JSON.stringify(schema)}`); return }
	}
}
tryCase("dependentRequired", { type: "object", dependentRequired: { a: ["b"] } }, [[{ a: 1, b: 2 }, true], [{ a: 1 }, false], [{}, true]])
tryCase("$ref", { $defs: { S: { type: "string" } }, $ref: "#/$defs/S" }, [["x", true], [1, false]])
tryCase("if/then/else", { if: { type: "string" }, then: { type: "string", minLength: 2 }, else: { type: "number" } }, [["ab", true], ["a", false], [1, true], [true, false]])
if (msgs.length) fail1(msgs.slice(0, 5).join("\n"))
process.exit(0)
TS
runts "$f"
