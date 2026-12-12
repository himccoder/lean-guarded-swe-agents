// R4: local "$ref": "#/$defs/<name>" resolves against the root $defs wherever a subschema may appear.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "$ref"
	const v = []
	const $defs = {
		Name: { type: "string", minLength: 1 },
		Age: { type: "integer", minimum: 0 },
		Num: { type: "number" },
		Str: { type: "string" }
	}
	// root-level $ref
	v.push(
		...checkCases(j, L, { $ref: "#/$defs/Name", $defs }, [
			["a", true],
			["", false],
			[1, false]
		])
	)
	// $ref in properties
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: {
					name: { $ref: "#/$defs/Name" },
					age: { $ref: "#/$defs/Age" }
				},
				required: ["name"],
				$defs
			},
			[
				[{ name: "a" }, true],
				[{ name: "a", age: 3 }, true],
				[{ name: "" }, false],
				[{ name: "a", age: -1 }, false],
				[{ name: "a", age: 1.5 }, false],
				[{}, false]
			]
		)
	)
	// $ref in items
	v.push(
		...checkCases(
			j,
			L,
			{ type: "array", items: { $ref: "#/$defs/Num" }, $defs },
			[
				[[1, 2], true],
				[[], true],
				[[1, "a"], false]
			]
		)
	)
	// a $defs entry referencing another $defs entry (non-recursive chain)
	v.push(
		...checkCases(
			j,
			L,
			{
				$ref: "#/$defs/List",
				$defs: {
					List: { type: "array", items: { $ref: "#/$defs/Item" } },
					Item: { type: "string" }
				}
			},
			[
				[["x"], true],
				[[1], false],
				["x", false]
			]
		)
	)
	// $ref inside allOf / anyOf / not
	v.push(
		...checkCases(
			j,
			L,
			{ allOf: [{ $ref: "#/$defs/Str" }, { type: "string", maxLength: 3 }], $defs },
			[
				["ab", true],
				["abcd", false],
				[1, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			L,
			{ anyOf: [{ $ref: "#/$defs/Str" }, { $ref: "#/$defs/Num" }], $defs },
			[
				["a", true],
				[1, true],
				[true, false],
				[null, false]
			]
		)
	)
	v.push(
		...checkCases(j, L, { not: { $ref: "#/$defs/Str" }, $defs }, [
			[1, true],
			["a", false]
		])
	)
	// $ref in additionalProperties and patternProperties
	v.push(
		...checkCases(
			j,
			L,
			{ type: "object", additionalProperties: { $ref: "#/$defs/Num" }, $defs },
			[
				[{ a: 1 }, true],
				[{ a: "x" }, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				patternProperties: { "^n_": { $ref: "#/$defs/Num" } },
				$defs
			},
			[
				[{ n_a: 1, other: "x" }, true],
				[{ n_a: "x" }, false]
			]
		)
	)
	// unused $defs next to a normal schema impose no constraint
	v.push(
		...checkCases(j, L, { type: "string", $defs: { X: { type: "number" } } }, [
			["a", true],
			[1, false]
		])
	)
	finish(v)
})
