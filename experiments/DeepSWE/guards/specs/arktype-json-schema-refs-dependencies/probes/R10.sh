source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
ex({ enum: [{ a: 1, b: [1, 2] }, [1, { c: 2 }], "x", 3] }, [
	[{ a: 1, b: [1, 2] }, true], [[1, { c: 2 }], true], ["x", true], [3, true],
	[{ a: 1, b: [1, 3] }, false], [{ a: 1 }, false], [{ a: 1, b: [1, 2], extra: 1 }, false],
	[[1, { c: 3 }], false], [[1], false], [[], false], [{}, false], [4, false], ["y", false]
], "enum with nested object/array members")
ex({ enum: [[], {}, null] }, [[[], true], [{}, true], [null, true], [[1], false], [{ a: 1 }, false], [0, false]], "enum [[], {}, null]")
ex({ enum: [{ a: { b: { c: [1, [2, 3]] } } }] }, [
	[{ a: { b: { c: [1, [2, 3]] } } }, true], [{ a: { b: { c: [1, [2, 4]] } } }, false], [{ a: { b: { c: [1, [2]] } } }, false]
], "enum with deeply nested value")
done()
TS
runts "$f"
