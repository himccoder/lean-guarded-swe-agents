// R10: if/then/else - `if` is evaluated silently; when it matches the data must also match `then`,
//      otherwise it must match `else`; works for any JSON value type.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "if/then/else"
	const v = []
	// non-object values, no root type
	v.push(
		...checkCases(
			j,
			L,
			{
				if: { type: "number" },
				then: { type: "number", minimum: 0 },
				else: { type: "string" }
			},
			[
				[5, true],
				[0, true],
				["x", true],
				[-1, false],
				[true, false],
				[null, false],
				[{}, false],
				[[], false]
			]
		)
	)
	// strings with a root type
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "string",
				if: { type: "string", minLength: 3 },
				then: { type: "string", pattern: "^a" },
				else: { type: "string", pattern: "^b" }
			},
			[
				["abc", true],
				["b", true],
				["xyz", false],
				["a", false],
				[1, false]
			]
		)
	)
	// arrays
	v.push(
		...checkCases(
			j,
			L,
			{
				if: { type: "array", minItems: 2 },
				then: { type: "array", items: { type: "number" } },
				else: { type: "array", items: { type: "string" } }
			},
			[
				[[1, 2], true],
				[["a"], true],
				[[], true],
				[[1, "a"], false],
				[[1], false],
				[5, false]
			]
		)
	)
	// objects
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { country: { type: "string" }, postal: { type: "string" } },
				if: {
					type: "object",
					properties: { country: { const: "US" } },
					required: ["country"]
				},
				then: {
					type: "object",
					properties: { postal: { type: "string", pattern: "^[0-9]{5}$" } }
				},
				else: {
					type: "object",
					properties: { postal: { type: "string", minLength: 1 } }
				}
			},
			[
				[{ country: "US", postal: "12345" }, true],
				[{ country: "CA", postal: "ABCDE" }, true],
				[{}, true],
				[{ country: "US", postal: "ABCDE" }, false],
				[{ country: "CA", postal: "" }, false]
			]
		)
	)
	// if + then only: data failing `if` is not rejected by it
	v.push(
		...checkCases(
			j,
			L,
			{
				if: { type: "string", minLength: 5 },
				then: { type: "string", pattern: "^x" }
			},
			[
				["xxxxxx", true],
				["y", true],
				[5, true],
				["yyyyyy", false]
			]
		)
	)
	// if + else only
	v.push(
		...checkCases(
			j,
			L,
			{ if: { type: "string" }, else: { type: "number", maximum: 10 } },
			[
				["anything", true],
				[3, true],
				[11, false],
				[null, false]
			]
		)
	)
	finish(v)
})
