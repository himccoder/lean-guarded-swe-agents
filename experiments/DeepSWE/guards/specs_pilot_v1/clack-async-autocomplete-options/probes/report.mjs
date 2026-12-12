// Summarise a vitest JSON report for one requirement ID (tests titled "<ID>: ...").
// usage: node report.mjs <report.json> <ID>
// exit 0: all tests for ID passed; 1: some failed (prints 1-5 lines); 2: cannot evaluate (no report / no test).
import fs from 'node:fs';

const [file, id] = process.argv.slice(2);
let data;
try {
	data = JSON.parse(fs.readFileSync(file, 'utf8'));
} catch {
	process.stdout.write(`could not read vitest report ${file}\n`);
	process.exit(2);
}
const prefix = `${id}: `;
const tests = [];
const loadErrors = [];
for (const f of data.testResults ?? []) {
	const ar = f.assertionResults ?? [];
	if (ar.length === 0 && f.status === 'failed' && f.message) loadErrors.push(f.message);
	for (const a of ar) if ((a.title ?? '').startsWith(prefix)) tests.push(a);
}
const first = (s) =>
	String(s ?? '')
		.replace(/\x1b\[[0-9;]*m/g, '')
		.split('\n')
		.map((l) => l.trim())
		.filter(Boolean)[0]
		?.slice(0, 400) ?? '';
if (tests.length === 0) {
	if (loadErrors.length) {
		process.stdout.write(`${id}: the probe test module failed to load against the repo: ${first(loadErrors[0])}\n`);
		process.exit(1);
	}
	process.stdout.write(`${id}: no probe test found in the vitest report\n`);
	process.exit(2);
}
const failed = tests.filter((t) => t.status !== 'passed');
if (failed.length === 0) process.exit(0);
const msgs = failed.map((t) => first(t.failureMessages?.[0]).replace(/^Error: /, ''));
const cannot = msgs.every((m) => m.includes('GUARD_CANNOT_EVALUATE'));
for (const [i, t] of failed.slice(0, 5).entries()) {
	const name = t.title.slice(prefix.length);
	process.stdout.write(`${failed.length > 1 ? `[${name}] ` : ''}${msgs[i] || 'failed (no message)'}\n`);
}
process.exit(cannot ? 2 : 1);
