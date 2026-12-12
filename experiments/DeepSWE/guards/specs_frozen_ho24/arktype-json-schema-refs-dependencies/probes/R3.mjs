// R3: dependentSchemas - if the trigger key is present, the whole object must validate against the schema.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "dependentSchemas"
	const v = []
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { a: { type: "number" } },
				dependentSchemas: {
					a: {
						type: "object",
						properties: { b: { type: "string" } },
						required: ["b"]
					}
				}
			},
			[
				[{}, true],
				[{ b: 1 }, true],
				[{ a: 1, b: "x" }, true],
				[{ a: 1 }, false],
				[{ a: 1, b: 2 }, false],
				[{ a: "x", b: "y" }, false]
			]
		)
	)
	// several triggers, one with a boolean schema, plus a schema constraining minProperties
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				dependentSchemas: {
					x: false,
					y: { type: "object", minProperties: 3 }
				}
			},
			[
				[{}, true],
				[{ z: 1 }, true],
				[{ x: 1 }, false],
				[{ y: 1 }, false],
				[{ y: 1, a: 1, b: 2 }, true],
				[{ x: 1, y: 1, a: 1 }, false]
			]
		)
	)
	// combined with additionalProperties: false on the root
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { a: { type: "number" }, b: { type: "number" } },
				additionalProperties: false,
				dependentSchemas: {
					a: {
						type: "object",
						properties: { b: { type: "number", minimum: 10 } },
						required: ["b"]
					}
				}
			},
			[
				[{ b: 1 }, true],
				[{ a: 1, b: 10 }, true],
				[{ a: 1, b: 1 }, false],
				[{ a: 1 }, false],
				[{ a: 1, b: 10, c: 1 }, false]
			]
		)
	)
	finish(v)
})
