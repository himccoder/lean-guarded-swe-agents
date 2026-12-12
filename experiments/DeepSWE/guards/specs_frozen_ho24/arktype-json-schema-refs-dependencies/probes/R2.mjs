// R2: draft-07 `dependencies`: array value => dependent keys required; schema value => object must match it.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "dependencies"
	const v = []
	// array form
	v.push(
		...checkCases(j, L, { type: "object", dependencies: { a: ["b", "c"] } }, [
			[{}, true],
			[{ b: 1 }, true],
			[{ a: 1, b: 1, c: 1 }, true],
			[{ a: 1 }, false],
			[{ a: 1, b: 1 }, false],
			[{ a: null, b: 1 }, false]
		])
	)
	// schema form
	const dep = {
		type: "object",
		properties: { b: { type: "string" } },
		required: ["b"]
	}
	v.push(
		...checkCases(j, L, { type: "object", dependencies: { a: dep } }, [
			[{}, true],
			[{ b: 1 }, true],
			[{ a: 1, b: "x" }, true],
			[{ a: 1 }, false],
			[{ a: 1, b: 2 }, false]
		])
	)
	// mixed forms + properties on the root
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { a: { type: "number" } },
				dependencies: {
					a: ["b"],
					c: {
						type: "object",
						properties: { d: { type: "number" } },
						required: ["d"]
					}
				}
			},
			[
				[{}, true],
				[{ a: 1, b: 1 }, true],
				[{ c: 1, d: 2 }, true],
				[{ a: 1, b: 1, c: 1, d: 2 }, true],
				[{ a: 1 }, false],
				[{ c: 1 }, false],
				[{ c: 1, d: "x" }, false],
				[{ a: 1, c: 1, d: 2 }, false],
				[{ a: "x", b: 1 }, false]
			]
		)
	)
	// combined with required / additionalProperties: false / propertyNames
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { a: { type: "number" }, b: { type: "number" }, c: { type: "number" } },
				required: ["c"],
				additionalProperties: false,
				dependencies: {
					a: ["b"],
					b: { type: "object", properties: { b: { type: "number", minimum: 10 } } }
				}
			},
			[
				[{ c: 1 }, true],
				[{ a: 1, b: 10, c: 1 }, true],
				[{ a: 1, c: 1 }, false],
				[{ a: 1, b: 5, c: 1 }, false],
				[{ a: 1, b: 10, c: 1, d: 1 }, false],
				[{ a: 1, b: 10 }, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				propertyNames: { type: "string", maxLength: 3 },
				dependencies: { foo: ["bar"] }
			},
			[
				[{ foo: 1, bar: 2 }, true],
				[{ bar: 1 }, true],
				[{ foo: 1 }, false]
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
				properties: { inner: { type: "object", dependencies: { a: ["b"] } } }
			},
			[
				[{ inner: { a: 1, b: 2 } }, true],
				[{ inner: { a: 1 } }, false]
			]
		)
	)
	finish(v)
})
