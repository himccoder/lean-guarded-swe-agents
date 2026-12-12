import fs from 'node:fs';
import { fail, check, load, loadMod, withStack, rt, mk, ann } from './common.mjs';
const sh = process.env.GUARD_SHARED;
if (!fs.existsSync(sh + '/build_ok')) {
  let log = ''; try { log = fs.readFileSync(sh + '/tsc.log', 'utf8').split('\n').slice(0, 4).join('\n'); } catch {}
  fail('tsc build of /app/src produced no lib/index.js:', log);
}
let SuperJSON;
try { SuperJSON = await load(); } catch (e) { fail('importing src/index.js failed: ' + String(e).slice(0, 300)); }
const need = [['error-stack.js', ['processStackString', 'processStackFrames', 'normalizeStackNewlines']], ['error-options.js', ['normalizeErrorStackOptions']], ['error-sanitizer.js', ['sanitizeMessage']], ['error-class-registry.js', ['ErrorClassRegistry']]];
for (const [f, names] of need) {
  let m; try { m = await loadMod(f); } catch (e) { fail(`module src/${f.replace('.js', '.ts')} missing or not importable: ` + String(e).slice(0, 200)); }
  for (const n of names) check(typeof m[n] === 'function', `src/${f} must export a function named ${n}; found ${typeof m[n]}`);
}
try {
  const sj = mk(SuperJSON, { mode: 'string' }, 'stack');
  check(typeof sj.registerErrorStackProcessor === 'function', 'SuperJSON instance has no registerErrorStackProcessor(className, fn) method');
  const e = withStack('boom', 'Error: boom\n    at a (/x/a.js:1:1)');
  const res = sj.serialize(e);
  check(ann(res) === 'Error/stack', `new SuperJSON({errorStack:{mode:'string'}}) with allowErrorProps('stack'): expected annotation 'Error/stack' for an Error, observed ${JSON.stringify(res.meta)}`);
  const out = rt(sj, e);
  check(out instanceof Error && typeof out.stack === 'string' && out.stack.startsWith('Error: boom'), `round trip of Error with string-mode stack: expected Error whose stack starts with 'Error: boom', observed ${out && out.stack}`);
} catch (err) { fail('simplest errorStack string-mode round trip crashed: ' + String(err && err.stack || err).split('\n').slice(0, 3).join(' | ')); }
process.exit(0);
