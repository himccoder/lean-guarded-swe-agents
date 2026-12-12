source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
const tree = { $defs: { Node: { type: "object", properties: { value: { type: "number" }, children: { type: "array", items: { $ref: "#/$defs/Node" } } }, required: ["value"] } }, $ref: "#/$defs/Node" }
ex(tree, [
	[{ value: 1 }, true], [{ value: 1, children: [] }, true],
	[{ value: 1, children: [{ value: 2 }, { value: 3, children: [{ value: 4, children: [{ value: 5 }] }] }] }, true],
	[{ value: 1, children: [{ value: "x" }] }, false],
	[{ value: 1, children: [{ value: 2, children: [{ value: 3, children: [{}] }] }] }, false],
	[{ children: [] }, false], ["x", false]
], "recursive Node via items")
// mutual recursion
ex({ $defs: { A: { type: "object", properties: { b: { $ref: "#/$defs/B" } } }, B: { type: "object", properties: { a: { $ref: "#/$defs/A" }, n: { type: "number" } } } }, $ref: "#/$defs/A" }, [
	[{}, true], [{ b: {} }, true], [{ b: { a: { b: { n: 1 } } } }, true], [{ b: { a: { b: { n: "x" } } } }, false], [{ b: { n: "x" } }, false]
], "mutually recursive A/B")
done()
TS
runts "$f"
