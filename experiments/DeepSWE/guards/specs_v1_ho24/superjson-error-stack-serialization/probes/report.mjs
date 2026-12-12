import fs from 'node:fs';
const [, , jsonPath, logPath] = process.argv;
let d;
try {
  d = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
} catch (e) {
  console.log('probe could not run vitest');
  try { console.log(fs.readFileSync(logPath, 'utf8').split('\n').slice(-5).join('\n')); } catch {}
  process.exit(2);
}
const failed = [];
let total = 0;
for (const f of d.testResults || []) {
  for (const a of f.assertionResults || []) {
    total++;
    if (a.status === 'failed') {
      const msg = String((a.failureMessages || [''])[0]).split('\n')[0].replace(/^(AssertionError|Error): /, '').slice(0, 400);
      failed.push(`${a.title}: ${msg}`);
    }
  }
  if (f.status === 'failed' && !(f.assertionResults || []).length) {
    console.log('probe file failed to load: ' + String(f.message || '').split('\n')[0].slice(0, 300));
    process.exit(2);
  }
}
if (total === 0) { console.log('no tests ran'); process.exit(2); }
if (failed.length === 0) process.exit(0);
console.log(failed.slice(0, 5).join('\n'));
process.exit(1);
