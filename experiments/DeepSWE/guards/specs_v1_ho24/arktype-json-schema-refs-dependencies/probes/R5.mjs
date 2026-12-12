// R5: $ref supports recursion (self-recursive and mutually recursive $defs).
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "recursive $ref"
	const v = []
	// self recursion through array items
	v.push(
		...checkCases(
			j,
			L,
			{
				$defs: {
					Tree: {
						type: "object",
						properties: {
							value: { type: "number" },
							children: { type: "array", items: { $ref: "#/$defs/Tree" } }
						},
						required: ["value"]
					}
				},
				$ref: "#/$defs/Tree"
			},
			[
				[{ value: 1 }, true],
				[
					{
						value: 1,
						children: [{ value: 2, children: [{ value: 3, children: [] }] }]
					},
					true
				],
				[{ value: 1, children: [{ value: "x" }] }, false],
				[{ value: 1, children: [{ value: 2, children: [{}] }] }, false],
				[{ children: [] }, false],
				["x", false]
			]
		)
	)
	// self recursion through a property, referenced from a non-$ref root
	v.push(
		...checkCases(
			j,
			L,
			{
				$defs: {
					Node: {
						type: "object",
						properties: {
							v: { type: "string" },
							next: { $ref: "#/$defs/Node" }
						},
						required: ["v"]
					}
				},
				type: "object",
				properties: { head: { $ref: "#/$defs/Node" } },
				required: ["head"]
			},
			[
				[{ head: { v: "a" } }, true],
				[{ head: { v: "a", next: { v: "b", next: { v: "c" } } } }, true],
				[{ head: { v: "a", next: { v: 1 } } }, false],
				[{ head: { v: "a", next: { v: "b", next: {} } } }, false],
				[{ head: { v: "a", next: "x" } }, false],
				[{}, false]
			]
		)
	)
	// mutual recursion A -> B -> A
	v.push(
		...checkCases(
			j,
			L,
			{
				$defs: {
					A: { type: "object", properties: { b: { $ref: "#/$defs/B" } } },
					B: {
						type: "object",
						properties: { a: { $ref: "#/$defs/A" }, n: { type: "number" } }
					}
				},
				$ref: "#/$defs/A"
			},
			[
				[{}, true],
				[{ b: { a: { b: { n: 1 } } } }, true],
				[{ b: { a: { b: { n: "x" } } } }, false],
				[{ b: { a: 5 } }, false]
			]
		)
	)
	finish(v)
})
