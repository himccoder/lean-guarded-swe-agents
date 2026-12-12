// R12: if/then/else nests inside then/else, combines with type/properties/other keywords,
//      and several conditions can be chained through allOf.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const v = []
	// nesting inside then and else
	v.push(
		...checkCases(
			j,
			"nested if/then/else",
			{
				if: { type: "number" },
				then: {
					if: { type: "number", minimum: 10 },
					then: { type: "number", multipleOf: 2 },
					else: { type: "number", maximum: 5 }
				},
				else: {
					if: { type: "string", minLength: 3 },
					then: { type: "string", pattern: "^a" },
					else: { type: "string" }
				}
			},
			[
				[12, true],
				[3, true],
				["abc", true],
				["x", true],
				[11, false],
				[7, false],
				["xyz", false],
				[true, false]
			]
		)
	)
	// combined with type, properties, required, additionalProperties
	v.push(
		...checkCases(
			j,
			"if/then/else with type/properties/required/additionalProperties",
			{
				type: "object",
				properties: {
					kind: { type: "string" },
					radius: { type: "number" },
					side: { type: "number" }
				},
				required: ["kind"],
				additionalProperties: false,
				if: {
					type: "object",
					properties: { kind: { const: "circle" } },
					required: ["kind"]
				},
				then: {
					type: "object",
					properties: { radius: { type: "number" } },
					required: ["radius"]
				},
				else: {
					type: "object",
					properties: { side: { type: "number" } },
					required: ["side"]
				}
			},
			[
				[{ kind: "circle", radius: 1 }, true],
				[{ kind: "square", side: 2 }, true],
				[{ kind: "circle" }, false],
				[{ kind: "square", radius: 1 }, false],
				[{ kind: "circle", radius: 1, extra: 1 }, false],
				[{ radius: 1 }, false],
				["circle", false]
			]
		)
	)
	// combined with composition keywords on the same schema
	v.push(
		...checkCases(
			j,
			"if/then/else with anyOf",
			{
				anyOf: [{ type: "string" }, { type: "number" }],
				if: { type: "string" },
				then: { type: "string", minLength: 2 }
			},
			[
				["ab", true],
				[1, true],
				["a", false],
				[true, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"if/then/else with not",
			{
				not: { type: "null" },
				if: { type: "number" },
				then: { type: "number", minimum: 0 }
			},
			[
				[1, true],
				["x", true],
				[-1, false],
				[null, false]
			]
		)
	)
	// chained via allOf, each entry with its own if/then/else
	v.push(
		...checkCases(
			j,
			"if/then/else chained via allOf",
			{
				type: "object",
				properties: {
					a: { type: "string" },
					b: { type: "string" },
					c: { type: "number" }
				},
				allOf: [
					{
						if: {
							type: "object",
							properties: { a: { const: "x" } },
							required: ["a"]
						},
						then: {
							type: "object",
							properties: { b: { type: "string" } },
							required: ["b"]
						}
					},
					{
						if: {
							type: "object",
							properties: { b: { const: "y" } },
							required: ["b"]
						},
						then: {
							type: "object",
							properties: { c: { type: "number" } },
							required: ["c"]
						},
						else: {
							type: "object",
							properties: { c: { type: "number", maximum: 0 } }
						}
					}
				]
			},
			[
				[{}, true],
				[{ a: "x", b: "z" }, true],
				[{ a: "x", b: "y", c: 1 }, true],
				[{ c: -1 }, true],
				[{ a: "x" }, false],
				[{ a: "x", b: "y" }, false],
				[{ c: 5 }, false]
			]
		)
	)
	finish(v)
})
