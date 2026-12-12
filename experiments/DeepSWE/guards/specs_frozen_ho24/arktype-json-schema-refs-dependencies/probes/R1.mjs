// R1: dependentRequired - if the trigger key is present, every listed dependent key must be present.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "dependentRequired"
	const v = []
	v.push(
		...checkCases(j, L, { type: "object", dependentRequired: { a: ["b", "c"] } }, [
			[{}, true],
			[{ b: 1 }, true],
			[{ a: 1, b: 1, c: 1 }, true],
			[{ a: 0, b: 0, c: 0 }, true],
			[{ a: 1 }, false],
			[{ a: 1, b: 1 }, false],
			[{ a: null, b: 1 }, false]
		])
	)
	v.push(
		...checkCases(
			j,
			L,
			{ type: "object", dependentRequired: { a: ["b"], c: ["d"], e: [] } },
			[
				[{ c: 1 }, false],
				[{ a: 1, b: 1, c: 1 }, false],
				[{ c: 1, d: 1 }, true],
				[{ e: 1 }, true],
				[{ a: 1, b: 1, c: 1, d: 1, e: 1 }, true]
			]
		)
	)
	// combined with properties / required / additionalProperties: false
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: {
					name: { type: "string" },
					card: { type: "number" },
					billing: { type: "string" }
				},
				required: ["name"],
				additionalProperties: false,
				dependentRequired: { card: ["billing"] }
			},
			[
				[{ name: "x" }, true],
				[{ name: "x", billing: "y" }, true],
				[{ name: "x", card: 1, billing: "y" }, true],
				[{ name: "x", card: 1 }, false],
				[{ name: "x", card: 1, billing: "y", extra: 1 }, false],
				[{ card: 1, billing: "y" }, false]
			]
		)
	)
	// combined with additionalProperties schema and maxProperties (predicate-based keywords)
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { a: { type: "number" } },
				additionalProperties: { type: "number" },
				maxProperties: 3,
				dependentRequired: { a: ["b"] }
			},
			[
				[{ a: 1, b: 2 }, true],
				[{ b: 2 }, true],
				[{ a: 1 }, false],
				[{ a: 1, b: "x" }, false],
				[{ a: 1, b: 2, c: 3, d: 4 }, false]
			]
		)
	)
	// combined with propertyNames
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				propertyNames: { type: "string", maxLength: 3 },
				dependentRequired: { foo: ["bar"] }
			},
			[
				[{ foo: 1, bar: 2 }, true],
				[{ bar: 1 }, true],
				[{ foo: 1 }, false],
				[{ toolong: 1 }, false]
			]
		)
	)
	// nested object schema
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: {
					inner: { type: "object", dependentRequired: { a: ["b"] } }
				}
			},
			[
				[{}, true],
				[{ inner: { a: 1, b: 2 } }, true],
				[{ inner: { a: 1 } }, false]
			]
		)
	)
	finish(v)
})
