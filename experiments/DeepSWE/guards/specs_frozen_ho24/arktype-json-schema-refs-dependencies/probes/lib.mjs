// Shared helpers for the probes of arktype-json-schema-refs-dependencies.
// Each probe is run as: node --conditions=ark-ts --import=tsx /guard/probes/<id>.mjs (cwd /app).
// Exit codes: 0 requirement holds, 1 violated (1-5 lines printed), 2 probe could not evaluate.

const MAX_LINES = 5

export const show = v => {
	let s
	try {
		s = JSON.stringify(v)
	} catch {
		s = String(v)
	}
	if (s === undefined) s = String(v)
	return s.length > 220 ? s.slice(0, 217) + "..." : s
}

export const firstLine = e => {
	const s = e instanceof Error ? `${e.name}: ${e.message}` : String(e)
	const line = s.split("\n")[0]
	return line.length > 220 ? line.slice(0, 217) + "..." : line
}

export const errorText = e =>
	e instanceof Error ? `${e.name}: ${e.message}` : String(e)

const isArkErrors = r =>
	Array.isArray(r) && r !== null && r.constructor?.name === "ArkErrors"

export const load = async () => {
	let m
	try {
		m = await import("/app/ark/json-schema/index.ts")
	} catch (e) {
		console.log(
			"probe could not import @ark/json-schema (ark/json-schema/index.ts): " +
				firstLine(e)
		)
		process.exit(2)
	}
	if (typeof m.jsonSchemaToType !== "function") {
		console.log("@ark/json-schema no longer exports a jsonSchemaToType function")
		process.exit(1)
	}
	return m.jsonSchemaToType
}

// Validates every [data, expectedValid] pair against jsonSchemaToType(schema).
// A value counts as valid only if both t(data) returns no ArkErrors and t.allows(data) is true.
export const checkCases = (jsonSchemaToType, label, schema, cases) => {
	let t
	try {
		t = jsonSchemaToType(schema)
	} catch (e) {
		return [
			`${label}: jsonSchemaToType(${show(schema)}) threw "${firstLine(e)}"; expected it to convert`
		]
	}
	const out = []
	for (const [data, expected] of cases) {
		let viaCall, viaAllows
		try {
			viaCall = !isArkErrors(t(data))
		} catch (e) {
			out.push(
				`${label}: schema ${show(schema)}: validating ${show(data)} threw "${firstLine(e)}"`
			)
			continue
		}
		try {
			viaAllows = t.allows(data) === true
		} catch (e) {
			out.push(
				`${label}: schema ${show(schema)}: .allows(${show(data)}) threw "${firstLine(e)}"`
			)
			continue
		}
		const exp = expected ? "valid" : "invalid"
		if (viaCall !== expected || viaAllows !== expected) {
			const got =
				viaCall === viaAllows ?
					viaCall ? "valid" : "invalid"
				:	`t(data) ${viaCall ? "valid" : "invalid"} but t.allows(data) ${viaAllows}`
			out.push(
				`${label}: schema ${show(schema)}: data ${show(data)} expected ${exp}, got ${got}`
			)
		}
	}
	return out
}

export const finish = (violations, okMessage) => {
	if (violations.length === 0) {
		if (okMessage) console.log(okMessage)
		process.exit(0)
	}
	const lines = violations.slice(0, MAX_LINES - 1)
	for (const l of lines) console.log(l)
	if (violations.length > lines.length)
		console.log(`... and ${violations.length - lines.length} more violation(s) of the same requirement`)
	process.exit(1)
}

// Runs main() and maps unexpected probe-internal exceptions to exit 2.
export const runProbe = async main => {
	try {
		await main()
	} catch (e) {
		console.log("probe internal error (no information): " + firstLine(e))
		process.exit(2)
	}
}

// Expects an error whose text contains msg, raised by jsonSchemaToType(schema) or, failing that,
// by validating `sample` (which reaches the $ref) with t(sample) / t.allows(sample).
export const expectRefError = (j, schema, sample, msg) => {
	let t
	try {
		t = j(schema)
	} catch (e) {
		if (errorText(e).includes(msg)) return []
		return [
			`jsonSchemaToType(${show(schema)}) threw "${firstLine(e)}"; expected an error containing "${msg}"`
		]
	}
	for (const run of [() => t(sample), () => t.allows(sample)]) {
		try {
			run()
		} catch (e) {
			if (errorText(e).includes(msg)) return []
			return [
				`validating ${show(sample)} against jsonSchemaToType(${show(schema)}) threw "${firstLine(e)}"; expected an error containing "${msg}"`
			]
		}
	}
	return [
		`jsonSchemaToType(${show(schema)}) did not throw; expected an error containing "${msg}"`
	]
}
