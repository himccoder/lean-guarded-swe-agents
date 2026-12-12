// R11: `if` without then/else is a valid no-op; then/else without `if` are ignored.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const v = []
	v.push(
		...checkCases(j, "if alone", { if: { type: "string" } }, [
			[1, true],
			["a", true],
			[null, true],
			[true, true],
			[{}, true],
			[[], true]
		])
	)
	v.push(
		...checkCases(
			j,
			"if alone",
			{ type: "number", if: { type: "number", minimum: 5 } },
			[
				[1, true],
				[10, true],
				["a", false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"then without if",
			{ type: "number", then: { type: "string" } },
			[
				[1, true],
				["a", false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"else without if",
			{ type: "number", else: { type: "string" } },
			[
				[1, true],
				["a", false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"then/else without if",
			{
				type: "object",
				properties: { a: { type: "number" } },
				then: { type: "object", properties: { a: { type: "string" } }, required: ["a"] },
				else: false
			},
			[
				[{}, true],
				[{ a: 1 }, true],
				[{ a: "x" }, false]
			]
		)
	)
	finish(v)
})
