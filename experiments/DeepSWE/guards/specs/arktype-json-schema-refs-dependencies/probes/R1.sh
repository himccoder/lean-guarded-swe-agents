source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
// no properties declared; multiple dependents; chained triggers
ex({ type: "object", dependentRequired: { a: ["b", "c"], d: ["a"] } }, [
	[{}, true], [{ b: 1 }, true], [{ c: 1 }, true],
	[{ a: 1 }, false], [{ a: 1, b: 1 }, false], [{ a: 1, c: 1 }, false],
	[{ a: 1, b: 1, c: 1 }, true],
	[{ d: 1 }, false], [{ d: 1, a: 1, b: 1, c: 1 }, true], [{ d: 1, b: 1, c: 1 }, false]
], "dependentRequired a->[b,c], d->[a]")
// empty dependents list imposes nothing
ex({ type: "object", dependentRequired: { a: [] } }, [[{ a: 1 }, true], [{}, true]], "dependentRequired a->[]")
// combined with properties / required / additionalProperties:false
ex({ type: "object", properties: { a: { type: "string" }, b: { type: "number" }, c: { type: "boolean" } }, required: ["c"], additionalProperties: false, dependentRequired: { a: ["b"] } }, [
	[{ c: true }, true], [{ c: true, b: 1 }, true], [{ c: true, a: "x", b: 1 }, true],
	[{ c: true, a: "x" }, false], [{ a: "x", b: 1 }, false], [{ c: true, a: 5, b: 1 }, false],
	[{ c: true, z: 1 }, false]
], "properties+required+additionalProperties:false+dependentRequired")
// nested in a property and inside allOf
ex({ type: "object", properties: { inner: { type: "object", dependentRequired: { x: ["y"] } } } }, [
	[{ inner: { x: 1, y: 2 } }, true], [{ inner: { x: 1 } }, false], [{ inner: { y: 1 } }, true], [{}, true]
], "nested dependentRequired")
ex({ allOf: [{ type: "object", dependentRequired: { a: ["b"] } }, { type: "object", dependentRequired: { b: ["c"] } }] }, [
	[{ a: 1, b: 1, c: 1 }, true], [{ a: 1, b: 1 }, false], [{ a: 1 }, false], [{ b: 1 }, false], [{}, true]
], "allOf of two dependentRequired objects")
done()
TS
runts "$f"
