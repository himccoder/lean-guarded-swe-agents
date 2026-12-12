// R7: a $ref that is not of the form #/$defs/<name> is rejected with
//     "Only local $ref values of the form #/$defs/<name> are supported".
// The error may be raised by jsonSchemaToType or, failing that, when validating data that reaches the $ref.
import { expectRefError, finish, load, runProbe } from "./lib.mjs"

const MSG = "Only local $ref values of the form #/$defs/<name> are supported"

runProbe(async () => {
	const j = await load()
	const v = []
	const $defs = { Foo: { type: "string" } }
	for (const ref of [
		"#/definitions/Foo",
		"https://example.com/schemas/foo.json",
		"#/properties/foo"
	]) {
		v.push(...expectRefError(j, { $ref: ref, $defs }, "x", MSG))
		v.push(
			...expectRefError(
				j,
				{ type: "object", properties: { foo: { $ref: ref } }, $defs },
				{ foo: "x" },
				MSG
			)
		)
	}
	finish(v)
})
