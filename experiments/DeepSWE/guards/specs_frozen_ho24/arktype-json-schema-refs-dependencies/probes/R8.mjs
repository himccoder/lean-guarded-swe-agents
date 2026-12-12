// R8: a #/$defs/<name> $ref whose name is not in the root $defs is rejected with
//     'Unable to resolve $ref "#/$defs/NonExistentDef" from root $defs'.
import { expectRefError, finish, load, runProbe } from "./lib.mjs"

const MSG = 'Unable to resolve $ref "#/$defs/NonExistentDef" from root $defs'
const REF = "#/$defs/NonExistentDef"

runProbe(async () => {
	const j = await load()
	const v = []
	v.push(
		...expectRefError(
			j,
			{ $ref: REF, $defs: { Other: { type: "string" } } },
			"x",
			MSG
		)
	)
	v.push(...expectRefError(j, { $ref: REF }, "x", MSG))
	v.push(
		...expectRefError(
			j,
			{
				type: "object",
				properties: { foo: { $ref: REF } },
				$defs: { Other: { type: "string" } }
			},
			{ foo: "x" },
			MSG
		)
	)
	finish(v)
})
