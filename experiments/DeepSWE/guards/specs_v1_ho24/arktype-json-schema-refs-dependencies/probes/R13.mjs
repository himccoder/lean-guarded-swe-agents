// R13: if/then/else accept $ref and boolean schemas (if: true always matches, if: false never matches).
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const v = []
	v.push(
		...checkCases(
			j,
			"$ref in if/then/else",
			{
				$defs: {
					Str: { type: "string" },
					Long: { type: "string", minLength: 5 },
					Num: { type: "number" }
				},
				if: { $ref: "#/$defs/Str" },
				then: { $ref: "#/$defs/Long" },
				else: { $ref: "#/$defs/Num" }
			},
			[
				["hello", true],
				[3, true],
				["hi", false],
				[true, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"if: true",
			{ if: true, then: { type: "string" }, else: { type: "number" } },
			[
				["a", true],
				[1, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"if: false",
			{ if: false, then: { type: "string" }, else: { type: "number" } },
			[
				[1, true],
				["a", false]
			]
		)
	)
	v.push(
		...checkCases(j, "then: false", { if: { type: "string" }, then: false }, [
			[1, true],
			["a", false]
		])
	)
	v.push(
		...checkCases(
			j,
			"then: true / else: false",
			{ if: { type: "string" }, then: true, else: false },
			[
				["a", true],
				[1, false]
			]
		)
	)
	finish(v)
})
