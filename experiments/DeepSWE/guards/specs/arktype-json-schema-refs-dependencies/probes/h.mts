// Shared helper for guard probes. Imported by absolute path /guard/probes/h.mts
import { jsonSchemaToType } from "/app/ark/json-schema/index.ts"

const fails: string[] = []
const short = (v: unknown) => {
	const s = JSON.stringify(v)
	return s.length > 140 ? s.slice(0, 140) + "..." : s
}
const bail2 = (msg: string): never => {
	console.log("COULD NOT EVALUATE: " + msg)
	process.exit(2)
}
export const build = (schema: unknown, label = "schema"): any => {
	try {
		return jsonSchemaToType(schema as never)
	} catch (e: any) {
		return bail2(
			`jsonSchemaToType(${short(schema)}) threw while building ${label}: ${String(e?.message ?? e).split("\n")[0].slice(0, 300)}`
		)
	}
}
export const allows = (t: any, data: unknown): boolean => {
	try {
		return !!t.allows(data)
	} catch (e: any) {
		return bail2(
			`validating ${short(data)} threw: ${String(e?.message ?? e).split("\n")[0].slice(0, 300)}`
		)
	}
}
// expect: assert t.allows(data) === expected
export const expectAllows = (
	schemaDesc: string,
	t: any,
	data: unknown,
	expected: boolean
) => {
	const got = allows(t, data)
	if (got !== expected) {
		fails.push(
			`schema ${schemaDesc}: value ${short(data)} expected to be ${expected ? "accepted" : "rejected"} but was ${got ? "accepted" : "rejected"}`
		)
	}
}
export const done = (): never => {
	if (fails.length) {
		console.log(fails.slice(0, 5).join("\n"))
		process.exit(1)
	}
	process.exit(0)
}
export const fail1 = (msg: string): never => {
	console.log(msg)
	process.exit(1)
}
export const errorMessage = (fn: () => unknown): string | undefined => {
	try {
		fn()
	} catch (e: any) {
		return String(e?.message ?? e)
	}
	return undefined
}
export { jsonSchemaToType }
export const ex = (schema: unknown, cases: [unknown, boolean][], desc?: string) => {
	const t = build(schema)
	const d = desc ?? short(schema)
	for (const [data, exp] of cases) expectAllows(d, t, data, exp)
}
