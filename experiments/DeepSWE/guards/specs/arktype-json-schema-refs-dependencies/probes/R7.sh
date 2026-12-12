source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
ex({ $defs: { NeedsB: { type: "object", properties: { b: { type: "number" } }, required: ["b"] } }, type: "object", dependentSchemas: { a: { $ref: "#/$defs/NeedsB" } } }, [
	[{}, true], [{ b: "x" }, true], [{ a: 1 }, false], [{ a: 1, b: "x" }, false], [{ a: 1, b: 2 }, true]
], "dependentSchemas a->$ref NeedsB")
// recursion through dependentSchemas
ex({ $defs: { Chain: { type: "object", properties: { next: { $ref: "#/$defs/Chain" } }, dependentSchemas: { next: { type: "object", properties: { id: { type: "number" } }, required: ["id"] } } } }, $ref: "#/$defs/Chain" }, [
	[{}, true], [{ next: {} }, false], [{ id: 1, next: {} }, true], [{ id: 1, next: { next: {} } }, false],
	[{ id: 1, next: { id: 2, next: { id: 3 } } }, true]
], "recursive Chain with dependentSchemas -> inline schema")
// ref'd def containing dependentRequired, used from dependentSchemas
ex({ $defs: { Pair: { type: "object", dependentRequired: { x: ["y"] } } }, type: "object", dependentSchemas: { t: { $ref: "#/$defs/Pair" } } }, [
	[{ x: 1 }, true], [{ t: 1 }, true], [{ t: 1, x: 1 }, false], [{ t: 1, x: 1, y: 1 }, true]
], "dependentSchemas t->$ref Pair (dependentRequired x->y)")
done()
TS
runts "$f"
