source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
ex({ $defs: { Tree: { anyOf: [{ type: "null" }, { type: "object", properties: { v: { type: "number" }, left: { $ref: "#/$defs/Tree" }, right: { $ref: "#/$defs/Tree" } }, required: ["v"] }] } }, $ref: "#/$defs/Tree" }, [
	[null, true], [{ v: 1 }, true], [{ v: 1, left: null, right: { v: 2, left: null, right: null } }, true],
	[{ v: 1, left: { v: 2, left: { v: 3, right: null } } }, true],
	[{ v: 1, left: { v: "x" } }, false], [{ v: "x" }, false], [5, false], ["s", false], [{ v: 1, left: { v: 2, right: { v: 3, left: 7 } } }, false]
], "recursive Tree defined with anyOf")
ex({ $defs: { M: { type: "object", additionalProperties: { anyOf: [{ type: "number" }, { $ref: "#/$defs/M" }] } } }, $ref: "#/$defs/M" }, [
	[{}, true], [{ a: 1, b: { c: 2, d: { e: 3 } } }, true], [{ a: { b: { c: "x" } } }, false], [{ a: "x" }, false]
], "recursive map: anyOf [number, $ref M]")
ex({ $defs: { S: { type: "string" }, N: { type: "number" } }, anyOf: [{ $ref: "#/$defs/S" }, { $ref: "#/$defs/N" }] }, [["a", true], [1, true], [true, false], [null, false]], "anyOf of two $refs")
ex({ $defs: { S: { type: "string" } }, anyOf: [{ $ref: "#/$defs/S" }, { type: "null" }] }, [["a", true], [null, true], [1, false]], "anyOf [$ref string, null]")
ex({ $defs: { N: { type: "number" } }, type: "object", properties: { v: { anyOf: [{ $ref: "#/$defs/N" }, { type: "null" }] } } }, [[{ v: 1 }, true], [{ v: null }, true], [{ v: "a" }, false], [{}, true]], "anyOf with $ref nested in properties")
done()
TS
runts "$f"
