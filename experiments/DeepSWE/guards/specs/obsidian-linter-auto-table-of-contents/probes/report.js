// usage: node report.js <exit code when module missing>
const fs = require('fs');
const missing = Number(process.argv[2] || 2);
let r;
try { r = JSON.parse(fs.readFileSync(process.env.GUARD_TMP + '/result.json', 'utf8')); } catch (e) {
  let tail = '';
  try { tail = fs.readFileSync(process.env.GUARD_TMP + '/jest.log', 'utf8').split('\n').slice(-6).join('\n'); } catch (e2) {}
  console.log('probe could not run the jest harness (no result file). ' + tail);
  process.exit(2);
}
const show = (m) => console.log(m.slice(0, 6).map((s) => String(s).slice(0, 400)).join('\n'));
if (r.status === 'ok') process.exit(0);
if (r.status === 'import') { show(r.msgs); process.exit(missing); }
if (r.status === 'skip') { show(['cannot evaluate: ' + r.msgs[0]]); process.exit(2); }
show(r.msgs); process.exit(1);
