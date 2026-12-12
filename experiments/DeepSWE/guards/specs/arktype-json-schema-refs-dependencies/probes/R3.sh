source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
// dependent schema applies to the WHOLE object when trigger present
ex({ type: "object", dependentSchemas: { a: { type: "object", properties: { b: { type: "number" } }, required: ["b"] } } }, [
	[{}, true], [{ c: 1 }, true], [{ b: "x" }, true],
	[{ a: 1 }, false], [{ a: 1, b: "x" }, false], [{ a: 1, b: 2 }, true], [{ a: 1, b: 2, c: "z" }, true]
], "dependentSchemas a->{b:number required}")
// multiple triggers: each applies independently
ex({ type: "object", dependentSchemas: {
	a: { type: "object", properties: { x: { type: "number" } }, required: ["x"] },
	b: { type: "object", properties: { y: { type: "string" } }, required: ["y"] } } }, [
	[{ a: 1, x: 1 }, true], [{ a: 1 }, false],
	[{ b: 1, y: "s" }, true], [{ b: 1, y: 2 }, false],
	[{ a: 1, b: 1, x: 1 }, false], [{ a: 1, b: 1, x: 1, y: "s" }, true], [{ a: 1, b: 1, y: "s" }, false]
], "two dependentSchemas triggers")
// combined with properties, required, dependentRequired
ex({ type: "object", properties: { a: { type: "string" } }, required: ["a"], dependentRequired: { a: ["m"] },
	dependentSchemas: { a: { type: "object", properties: { n: { type: "number" } }, required: ["n"] } } }, [
	[{ a: "s", m: 1, n: 1 }, true], [{ a: "s", n: 1 }, false], [{ a: "s", m: 1 }, false], [{ m: 1, n: 1 }, false]
], "required a + dependentRequired + dependentSchemas")
// boolean dependent schemas
ex({ type: "object", dependentSchemas: { a: false, b: true } }, [
	[{}, true], [{ c: 1 }, true], [{ b: 1 }, true], [{ a: 1 }, false], [{ a: 1, b: 1 }, false]
], "dependentSchemas a:false, b:true")
done()
TS
runts "$f"
