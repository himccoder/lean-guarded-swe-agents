source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
ex({ type: "object", dependencies: { a: { type: "object", properties: { b: { type: "number" } }, required: ["b"] } } }, [
	[{}, true], [{ b: "x" }, true], [{ a: 1 }, false], [{ a: 1, b: "x" }, false], [{ a: 1, b: 2 }, true]
], "dependencies a->schema")
done()
TS
runts "$f"
