import fs from 'node:fs';
const [,, jsonPath, logPath] = process.argv;
let r;
try { r = JSON.parse(fs.readFileSync(jsonPath, 'utf8')); } catch (e) {
  console.log('probe could not run: ' + (fs.existsSync(logPath) ? fs.readFileSync(logPath,'utf8').split('\n').slice(-4).join(' | ') : e.message));
  process.exit(2);
}
const results = r.testResults.flatMap(t => t.assertionResults);
if (!results.length) {
  console.log('probe could not run: no tests executed: ' + r.testResults.map(t => (t.message||'').split('\n')[0]).join(' | '));
  process.exit(2);
}
const failed = results.filter(a => a.status === 'failed');
if (!failed.length) process.exit(0);
const out = [];
for (const a of failed.slice(0, 3)) {
  const msg = (a.failureMessages[0] || '').replace(/\u001b\[[0-9;]*m/g, '').split('\n').filter(l => l.trim() && !l.trim().startsWith('at ')).slice(0, 2).join(' ');
  out.push(`[${a.title}] ${msg}`.slice(0, 400));
}
console.log(out.join('\n'));
process.exit(1);
