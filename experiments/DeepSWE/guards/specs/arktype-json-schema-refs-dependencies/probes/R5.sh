source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
const defs = { S: { type: "string", minLength: 2 }, N: { type: "number" }, O: { type: "object", properties: { k: { type: "string" } }, required: ["k"] } }
ex({ $defs: defs, $ref: "#/$defs/S" }, [["ab", true], ["a", false], [1, false]], "root $ref -> S")
ex({ $defs: defs, type: "object", properties: { s: { $ref: "#/$defs/S" }, o: { $ref: "#/$defs/O" } }, required: ["s"] }, [
	[{ s: "ab" }, true], [{ s: "a" }, false], [{}, false], [{ s: "ab", o: { k: "v" } }, true], [{ s: "ab", o: {} }, false], [{ s: "ab", o: { k: 1 } }, false]
], "$ref in properties")
ex({ $defs: defs, type: "array", items: { $ref: "#/$defs/N" } }, [[[], true], [[1, 2], true], [[1, "a"], false]], "$ref in items")
ex({ $defs: defs, type: "object", additionalProperties: { $ref: "#/$defs/N" } }, [[{ a: 1 }, true], [{ a: "x" }, false], [{}, true]], "$ref in additionalProperties")
ex({ $defs: defs, allOf: [{ $ref: "#/$defs/S" }, { type: "string", maxLength: 3 }] }, [["ab", true], ["abcd", false], ["a", false]], "$ref in allOf")
ex({ $defs: defs, oneOf: [{ $ref: "#/$defs/S" }, { $ref: "#/$defs/N" }] }, [["ab", true], [1, true], [true, false], ["a", false]], "$ref in oneOf")
ex({ $defs: defs, not: { $ref: "#/$defs/N" } }, [["a", true], [1, false]], "$ref in not")
ex({ $defs: defs, type: "object", patternProperties: { "^x": { $ref: "#/$defs/N" } } }, [[{ x1: 1 }, true], [{ x1: "a" }, false], [{ y: "a" }, true]], "$ref in patternProperties")
// a def referring to another def
ex({ $defs: { A: { type: "array", items: { $ref: "#/$defs/B" } }, B: { type: "string" } }, $ref: "#/$defs/A" }, [[["a"], true], [[1], false], [[], true]], "def A -> def B")
done()
TS
runts "$f"
