// R14: a schema with object keywords but no `type` is treated as an implicit type: "object" schema,
//      i.e. it behaves exactly like the same schema with type: "object" added (also inside then/else
//      and dependentSchemas).
import { checkCases, finish, firstLine, load, runProbe, show } from "./lib.mjs"

const isErr = r => Array.isArray(r) && r?.constructor?.name === "ArkErrors"

runProbe(async () => {
	const j = await load()
	const v = []
	const schemas = [
		{ properties: { a: { type: "string" } }, required: ["a"] },
		{ properties: { a: { type: "number" } } },
		{ patternProperties: { "^x": { type: "number" } } },
		{ additionalProperties: false, properties: { a: true } },
		{ additionalProperties: { type: "number" } },
		{ maxProperties: 1 },
		{ minProperties: 1 },
		{ propertyNames: { type: "string", maxLength: 2 } },
		{ dependentRequired: { a: ["b"] } },
		{
			dependentSchemas: {
				a: { type: "object", properties: { b: { type: "string" } }, required: ["b"] }
			}
		},
		{ dependencies: { a: ["b"] } }
	]
	// arrays are deliberately not used as data (arktype's type: "object" admits them; not part of this check)
	const data = [
		"abc",
		1,
		null,
		true,
		{},
		{ a: "s" },
		{ a: 1 },
		{ x1: 1 },
		{ x1: "s" },
		{ a: "s", b: 1 },
		{ a: "s", b: "t" },
		{ ab: 1 },
		{ abc: 1 },
		{ a: 1, b: 2, c: 3 }
	]
	for (const s of schemas) {
		const explicitSchema = { ...s, type: "object" }
		let tImplicit, tExplicit
		try {
			tExplicit = j(explicitSchema)
		} catch (e) {
			// the explicit form is the reference; if it cannot be built this check carries no information
			// for this keyword unless the implicit form also fails the same way
			tExplicit = undefined
		}
		try {
			tImplicit = j(s)
		} catch (e) {
			v.push(
				`jsonSchemaToType(${show(s)}) threw "${firstLine(e)}"; a schema with object keywords and no 'type' must be treated as type: "object"`
			)
			continue
		}
		if (!tExplicit) continue
		for (const d of data) {
			const imp = !isErr(tImplicit(d))
			const exp = !isErr(tExplicit(d))
			if (imp !== exp) {
				v.push(
					`jsonSchemaToType(${show(s)}) judged ${show(d)} ${imp ? "valid" : "invalid"}, but the same schema with type: "object" judges it ${exp ? "valid" : "invalid"}`
				)
				break
			}
		}
	}
	// then/else without explicit type (the motivating case)
	v.push(
		...checkCases(
			j,
			"implicit object in then",
			{
				if: { type: "object", properties: { a: { const: 1 } }, required: ["a"] },
				then: { properties: { b: { type: "string" } }, required: ["b"] }
			},
			[
				[{ a: 1, b: "x" }, true],
				[{ a: 2 }, true],
				[{ a: 1 }, false],
				[{ a: 1, b: 2 }, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"implicit object in else",
			{
				if: { type: "object", properties: { a: { const: 1 } }, required: ["a"] },
				then: { type: "object" },
				else: { properties: { c: { type: "number" } }, required: ["c"] }
			},
			[
				[{ a: 1 }, true],
				[{ c: 1 }, true],
				[{ a: 2 }, false],
				[{ c: "x" }, false]
			]
		)
	)
	// `if` without type (objects only: for non-objects the implicit-object reading and plain JSON Schema differ)
	v.push(
		...checkCases(
			j,
			"implicit object in if",
			{
				if: { properties: { a: { const: 1 } }, required: ["a"] },
				then: { type: "object", properties: { b: { type: "string" } }, required: ["b"] }
			},
			[
				[{ a: 1, b: "x" }, true],
				[{ a: 2 }, true],
				[{ a: 1 }, false]
			]
		)
	)
	// array items without type
	v.push(
		...checkCases(
			j,
			"implicit object in items",
			{ type: "array", items: { properties: { x: { type: "number" } }, required: ["x"] } },
			[
				[[{ x: 1 }], true],
				[[{ x: "a" }], false],
				[[{}], false]
			]
		)
	)
	// dependentSchemas subschema without type
	v.push(
		...checkCases(
			j,
			"implicit object in dependentSchemas",
			{
				type: "object",
				dependentSchemas: {
					a: { properties: { b: { type: "string" } }, required: ["b"] }
				}
			},
			[
				[{}, true],
				[{ a: 1, b: "x" }, true],
				[{ a: 1 }, false]
			]
		)
	)
	finish(v)
})
