source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
ex({ type: "object", dependencies: { a: ["b", "c"], d: ["a"] } }, [
	[{}, true], [{ b: 1 }, true],
	[{ a: 1 }, false], [{ a: 1, b: 1 }, false], [{ a: 1, b: 1, c: 1 }, true],
	[{ d: 1 }, false], [{ d: 1, a: 1, b: 1, c: 1 }, true]
], "dependencies a->[b,c], d->[a]")
ex({ type: "object", properties: { a: { type: "string" }, b: { type: "number" } }, additionalProperties: false, dependencies: { a: ["b"] } }, [
	[{}, true], [{ b: 1 }, true], [{ a: "x", b: 1 }, true], [{ a: "x" }, false], [{ a: "x", b: 1, z: 1 }, false]
], "properties+additionalProperties:false+dependencies")
done()
TS
runts "$f"
