// R15: $ref (including recursive $ref) inside anyOf resolves correctly: each branch keeps its own meaning.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const v = []
	v.push(
		...checkCases(
			j,
			"anyOf of $refs",
			{
				$defs: { S: { type: "string" }, N: { type: "number" } },
				anyOf: [{ $ref: "#/$defs/S" }, { $ref: "#/$defs/N" }]
			},
			[
				["a", true],
				[1, true],
				[true, false],
				[null, false],
				[{}, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"recursive $ref in anyOf",
			{
				$defs: {
					Tree: {
						anyOf: [
							{ type: "number" },
							{ type: "array", items: { $ref: "#/$defs/Tree" } }
						]
					}
				},
				$ref: "#/$defs/Tree"
			},
			[
				[1, true],
				[[], true],
				[[1, [2, [3]]], true],
				["x", false],
				[[1, ["x"]], false],
				[[[[[true]]]], false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"recursive $ref in anyOf",
			{
				$defs: {
					Node: {
						type: "object",
						properties: {
							v: { type: "number" },
							next: { anyOf: [{ type: "null" }, { $ref: "#/$defs/Node" }] }
						},
						required: ["v", "next"]
					}
				},
				$ref: "#/$defs/Node"
			},
			[
				[{ v: 1, next: null }, true],
				[{ v: 1, next: { v: 2, next: { v: 3, next: null } } }, true],
				[{ v: 1, next: { v: 2 } }, false],
				[{ v: 1, next: { v: "x", next: null } }, false],
				[{ v: 1, next: 5 }, false]
			]
		)
	)
	v.push(
		...checkCases(
			j,
			"recursive $ref in anyOf",
			{
				$defs: {
					Expr: {
						anyOf: [
							{
								type: "object",
								properties: { num: { type: "number" } },
								required: ["num"]
							},
							{
								type: "object",
								properties: {
									op: { type: "string" },
									args: { type: "array", items: { $ref: "#/$defs/Expr" } }
								},
								required: ["op", "args"]
							}
						]
					}
				},
				type: "object",
				properties: { root: { $ref: "#/$defs/Expr" } },
				required: ["root"]
			},
			[
				[{ root: { num: 1 } }, true],
				[
					{
						root: {
							op: "+",
							args: [{ num: 1 }, { op: "-", args: [{ num: 2 }] }]
						}
					},
					true
				],
				[{ root: { op: "+", args: [{ num: "x" }] } }, false],
				[{ root: { op: "+", args: [{}] } }, false],
				[{ root: { op: "+" } }, false],
				[{ root: "x" }, false]
			]
		)
	)
	finish(v)
})
