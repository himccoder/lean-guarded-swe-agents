source /guard/probes/lib.sh
f="$GUARD_TMP/p.mts"
cat > "$f" <<'TS'
import { ex, done } from "/guard/probes/h.mts"
const S3 = { type: "string", minLength: 3 }, N0 = { type: "number", minimum: 0 }
ex({ if: { type: "string" }, then: S3, else: N0 }, [["abc", true], ["ab", false], [1, true], [-1, false], [true, false], [null, false]], "if string then S3 else N0")
ex({ if: { type: "string" }, then: S3 }, [["abc", true], ["ab", false], [1, true], [-5, true], [null, true], [{}, true]], "if/then only (non-matching values unconstrained)")
ex({ if: { type: "string" }, else: { type: "number" } }, [["ab", true], ["", true], [1, true], [true, false], [null, false]], "if/else only")
// 'if' alone and then/else without 'if' impose nothing
ex({ type: "string", if: { type: "string", minLength: 5 } }, [["a", true], ["abcdef", true], [1, false]], "type string + if alone")
ex({ type: "string", then: { type: "string", minLength: 10 }, else: { type: "string", maxLength: 1 } }, [["abc", true], ["", true], ["a very long string", true], [1, false]], "then/else without if are ignored")
// any JSON value type
ex({ if: { type: "array" }, then: { type: "array", minItems: 1 }, else: { type: "null" } }, [[[1], true], [[], false], [null, true], [1, false], ["x", false], [{}, false]], "if array")
ex({ if: { type: "boolean" }, then: { const: true } }, [[true, true], [false, false], [1, true], ["a", true], [null, true]], "if boolean then const true")
ex({ if: { type: "null" }, else: { type: "string" } }, [[null, true], ["a", true], [1, false]], "if null else string")
ex({ if: { type: "object", properties: { k: { const: 1 } }, required: ["k"] }, then: { type: "object", properties: { m: { type: "number" } }, required: ["m"] } }, [
	[{ k: 1, m: 2 }, true], [{ k: 1 }, false], [{ k: 2 }, true], [{}, true], ["s", true]
], "if object (applies to non-objects too)")
// boolean schemas
ex({ if: true, then: { type: "string" }, else: { type: "number" } }, [["a", true], [1, false]], "if:true")
ex({ if: false, then: { type: "string" }, else: { type: "number" } }, [[1, true], ["a", false]], "if:false")
ex({ if: { type: "string" }, then: true, else: false }, [["a", true], [1, false], [null, false]], "then:true else:false")
ex({ if: { type: "string" }, then: false }, [["a", false], [1, true]], "then:false")
done()
TS
runts "$f"
