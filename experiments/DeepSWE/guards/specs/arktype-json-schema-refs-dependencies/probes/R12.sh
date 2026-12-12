source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
// nesting in then
ex({ if: { type: "number" }, then: { if: { type: "number", minimum: 10 }, then: { type: "number", multipleOf: 10 }, else: { type: "number", maximum: 5 } }, else: { type: "string" } }, [
	[20, true], [15, false], [3, true], [7, false], ["s", true], [true, false]
], "if/then/else nested in then")
// nesting in else
ex({ if: { type: "string" }, then: { type: "string" }, else: { if: { type: "number" }, then: { type: "number", minimum: 0 }, else: { type: "null" } } }, [
	["x", true], [1, true], [-1, false], [null, true], [true, false]
], "if/then/else nested in else")
// chained allOf
const isTrue = (k: string) => ({ type: "object", properties: { [k]: { const: true } }, required: [k] })
const needs = (k: string) => ({ type: "object", properties: { [k]: { type: "number" } }, required: [k] })
ex({ type: "object", allOf: [{ if: isTrue("a"), then: needs("x") }, { if: isTrue("b"), then: needs("y") }] }, [
	[{}, true], [{ a: true }, false], [{ a: true, x: 1 }, true], [{ b: true }, false], [{ b: true, y: 1 }, true],
	[{ a: true, b: true, x: 1 }, false], [{ a: true, b: true, x: 1, y: 2 }, true], [{ a: false }, true], [{ a: true, x: "s" }, false]
], "allOf chain of two if/then")
// combined with type + properties + required on the same schema
ex({ type: "object", properties: { kind: { enum: ["a", "b"] }, x: { type: "number" } }, required: ["kind"],
	if: { type: "object", properties: { kind: { const: "a" } }, required: ["kind"] },
	then: needs("x"), else: { type: "object", properties: { y: { type: "string" } }, required: ["y"] } }, [
	[{ kind: "a", x: 1 }, true], [{ kind: "a" }, false], [{ kind: "b", y: "s" }, true], [{ kind: "b" }, false],
	[{ kind: "c", y: "s" }, false], [{ kind: "a", x: "s" }, false], [{ kind: "b", y: 1 }, false], [{ kind: "a", x: 1, y: 1 }, true], [{}, false]
], "type+properties+required+if/then/else")
// combined with enum and with anyOf
ex({ enum: [1, 5, "a"], if: { type: "number" }, then: { type: "number", minimum: 3 } }, [[5, true], [1, false], ["a", true], [2, false], [9, false]], "enum + if/then")
ex({ anyOf: [{ type: "string" }, { type: "number" }], if: { type: "number" }, then: { type: "number", minimum: 5 } }, [["a", true], [7, true], [3, false], [true, false]], "anyOf + if/then")
// $ref in if, then and else
ex({ $defs: { IsStr: { type: "string" }, Long: { type: "string", minLength: 3 }, Num: { type: "number" } }, if: { $ref: "#/$defs/IsStr" }, then: { $ref: "#/$defs/Long" }, else: { $ref: "#/$defs/Num" } }, [
	["abc", true], ["ab", false], [1, true], [true, false]
], "$ref in if/then/else")
// dependentRequired inside then
ex({ type: "object", properties: { mode: { type: "string" } }, if: { type: "object", properties: { mode: { const: "x" } }, required: ["mode"] }, then: { type: "object", dependentRequired: { p: ["q"] } } }, [
	[{ mode: "x", p: 1 }, false], [{ mode: "x", p: 1, q: 1 }, true], [{ mode: "y", p: 1 }, true], [{ p: 1 }, true]
], "dependentRequired inside then")
done()
TS
runts "$f"
