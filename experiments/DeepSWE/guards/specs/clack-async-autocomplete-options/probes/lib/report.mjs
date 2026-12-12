// Turn a vitest JSON report into the probe contract: 0 pass, 1 violated (print <=5 lines), 2 harness problem.
import fs from 'node:fs';
const [, , file, log, rc] = process.argv;
const tail = (p) => {
	try {
		return fs.readFileSync(p, 'utf8').trim().split('\n').slice(-6).join(' | ').slice(0, 600);
	} catch {
		return '(no log)';
	}
};
let j;
try {
	j = JSON.parse(fs.readFileSync(file, 'utf8'));
} catch {
	console.log(`probe harness: vitest wrote no JSON report (exit ${rc}): ${tail(log)}`);
	process.exit(2);
}
const clean = (s) =>
	String(s ?? '')
		.replace(/\x1b\[[0-9;]*m/g, '')
		.split('\n')[0]
		.replace(/^(Error|AssertionError|TypeError): /, '$1: ')
		.slice(0, 400);
const fails = [];
let total = 0;
let passed = 0;
let suiteErr = null;
for (const f of j.testResults ?? []) {
	if (f.status === 'failed' && (!f.assertionResults || f.assertionResults.length === 0)) suiteErr = f.message || 'suite failed';
	for (const a of f.assertionResults ?? []) {
		total++;
		if (a.status === 'passed') passed++;
		else if (a.status === 'failed') fails.push(`[${a.title}] ${clean((a.failureMessages ?? [])[0])}`);
	}
}
if (suiteErr) {
	const msg = clean(suiteErr);
	// The repo's own source failing to load/compile makes the feature unusable -> violation; anything else -> no info.
	if (/\/app\/packages\/(core|prompts)\/src/.test(suiteErr) || /does not provide an export named/.test(suiteErr)) {
		console.log(`loading the repo source failed: ${msg}`);
		process.exit(1);
	}
	console.log(`probe harness: test file failed to load: ${msg}`);
	process.exit(2);
}
if (fails.length) {
	for (const f of fails.slice(0, 5)) console.log(f);
	process.exit(1);
}
if (total === 0) {
	console.log(`probe harness: no tests ran (exit ${rc}): ${tail(log)}`);
	process.exit(2);
}
process.exit(0);
