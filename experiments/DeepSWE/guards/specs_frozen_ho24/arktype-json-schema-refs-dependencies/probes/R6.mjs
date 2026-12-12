// R6: $ref can be used as (or inside) a dependentSchemas schema, including recursive $defs.
import { checkCases, finish, load, runProbe } from "./lib.mjs"

runProbe(async () => {
	const j = await load()
	const L = "$ref in dependentSchemas"
	const v = []
	v.push(
		...checkCases(
			j,
			L,
			{
				type: "object",
				properties: { card: { type: "string" } },
				dependentSchemas: { card: { $ref: "#/$defs/Billing" } },
				$defs: {
					Billing: {
						type: "object",
						properties: { address: { type: "string" } },
						required: ["address"]
					}
				}
			},
			[
				[{}, true],
				[{ address: 5 }, true],
				[{ card: "x", address: "y" }, true],
				[{ card: "x" }, false],
				[{ card: "x", address: 1 }, false]
			]
		)
	)
	// recursive def whose dependentSchemas uses a $ref
	v.push(
		...checkCases(
			j,
			L,
			{
				$defs: {
					Node: {
						type: "object",
						properties: { child: { $ref: "#/$defs/Node" } },
						dependentSchemas: { child: { $ref: "#/$defs/HasName" } }
					},
					HasName: {
						type: "object",
						properties: { name: { type: "string" } },
						required: ["name"]
					}
				},
				$ref: "#/$defs/Node"
			},
			[
				[{}, true],
				[{ child: {}, name: "a" }, true],
				[{ child: { child: {}, name: "b" }, name: "a" }, true],
				[{ child: {} }, false],
				[{ child: { child: {} }, name: "a" }, false]
			]
		)
	)
	finish(v)
})
