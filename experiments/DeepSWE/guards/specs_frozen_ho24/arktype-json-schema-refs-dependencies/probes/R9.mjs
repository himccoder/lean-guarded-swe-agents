// R9: enum membership uses deep equality, so object/array members match structurally equal (fresh) values.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "enum"
	const v = []
	// note: every data value below is a fresh object, never the same reference as the enum member
	v.push(
		...checkCases(
			j,
			L,
			{
				enum: ["a", 1, null, true, { x: 1 }, [1, 2], { y: [1, { z: 2 }] }]
			},
			[
				["a", true],
				[1, true],
				[null, true],
				[true, true],
				[{ x: 1 }, true],
				[[1, 2], true],
				[{ y: [1, { z: 2 }] }, true],
				["b", false],
				[2, false],
				[false, false],
				[{ x: 2 }, false],
				[{ x: 1, extra: 0 }, false],
				[{}, false],
				[[1], false],
				[[2, 1], false],
				[[1, 2, 3], false],
				[{ y: [1, { z: 3 }] }, false]
			]
		)
	)
	// enum combined with type
	v.push(
		...checkCases(j, L, { type: "object", enum: [{ a: 1 }, { a: 2 }] }, [
			[{ a: 1 }, true],
			[{ a: 2 }, true],
			[{ a: 3 }, false]
		])
	)
	v.push(
		...checkCases(
			j,
			L,
			{ type: "array", items: { type: "number" }, enum: [[1, 2], []] },
			[
				[[1, 2], true],
				[[], true],
				[[1, 3], false]
			]
		)
	)
	// enum inside a property schema
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { p: { enum: [{ k: "v" }, ["x"]] } },
				required: ["p"]
			},
			[
				[{ p: { k: "v" } }, true],
				[{ p: ["x"] }, true],
				[{ p: { k: "w" } }, false],
				[{ p: ["y"] }, false]
			]
		)
	)
	finish(v)
})
