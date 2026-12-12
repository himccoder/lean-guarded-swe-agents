source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done, jsonSchemaToType, errorMessage, fail1 } from "/guard/probes/h.mts"
ex({ type: "object", properties: { a: { type: "string" } }, required: ["a"], additionalProperties: false }, [[{ a: "x" }, true], [{}, false], [{ a: "x", b: 1 }, false], [{ a: 1 }, false]], "object a required, no additional")
ex({ type: "object", properties: { a: { type: "number" } }, patternProperties: { "^x": { type: "string" } }, minProperties: 1 }, [[{ a: 1 }, true], [{ x1: "s" }, true], [{ x1: 1 }, false], [{}, false]], "object props+patternProperties+minProperties")
ex({ const: "foo" }, [["foo", true], ["bar", false]], "const")
ex({ type: ["string", "number"] }, [["a", true], [1, true], [true, false]], "type array")
ex({ type: "string", minLength: 2, maxLength: 3 }, [["ab", true], ["a", false], ["abcd", false]], "string lengths")
ex({ type: "array", items: { type: "number" }, minItems: 1 }, [[[1], true], [[], false], [["a"], false]], "array items")
ex({ type: "number", minimum: 5 }, [[5, true], [4, false], ["a", false]], "number minimum")
ex({ allOf: [{ type: "string", minLength: 1 }, { type: "string", maxLength: 3 }] }, [["ab", true], ["", false], ["abcd", false]], "allOf")
ex({ anyOf: [{ type: "string" }, { type: "number", minimum: 0 }] }, [["a", true], [1, true], [-1, false]], "anyOf")
ex({ not: { type: "string", maxLength: 3 } }, [[123, true], ["1234", true], ["123", false]], "not")
ex({ oneOf: [{ type: "string", minLength: 10 }, { const: "foo" }] }, [["foo", true], ["1234567890", true], ["bar", false]], "oneOf")
const out: string[] = []
const chk = (label: string, schema: unknown, want: string) => {
	const m = errorMessage(() => jsonSchemaToType(schema as never))
	if (m === undefined || !m.includes(want)) out.push(`${label}: expected parse error containing "${want}", got ${m === undefined ? "no error" : m.split("\n")[0].slice(0, 160)}`)
}
chk("empty schema {}", {}, "Provided JSON Schema must have at least one of the keys")
chk("unsupported type", { type: "foo" }, "Provided 'type' value must be a supported JSON Schema type")
chk("const and enum", { const: 1, enum: [1] }, "Provided JSON Schema cannot have both 'const' and 'enum' keywords.")
if (out.length) fail1(out.join("\n"))
done()
TS
runts "$f"
