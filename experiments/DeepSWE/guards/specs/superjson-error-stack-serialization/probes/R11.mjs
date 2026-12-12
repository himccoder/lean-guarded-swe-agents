import { check, fail, loadMod, noinfo, run, J } from './common.mjs';
import fs from 'node:fs';
run(async () => {
  if (!fs.existsSync(process.env.GUARD_SHARED + '/build_ok')) noinfo('build failed');
  let m;
  try { m = await loadMod('error-options.js'); } catch (e) { fail('src/error-options.ts is missing or not importable: ' + String(e).slice(0, 200)); }
  check(typeof m.normalizeErrorStackOptions === 'function', 'error-options.js must export normalizeErrorStackOptions');
  for (const v of [null, undefined, 'string', 'off']) {
    check(m.normalizeErrorStackOptions(v) === undefined, `normalizeErrorStackOptions(${J(v)}) must return undefined, observed ${J(m.normalizeErrorStackOptions(v))}`);
  }
  let r;
  try { r = await loadMod('error-class-registry.js'); } catch (e) { fail('src/error-class-registry.ts is missing or not importable: ' + String(e).slice(0, 200)); }
  check(typeof r.ErrorClassRegistry === 'function', 'error-class-registry.js must export class ErrorClassRegistry');
  const reg = new r.ErrorClassRegistry();
  const fn = o => o;
  check(reg.has('Foo') === false && reg.getProcessor('Foo') === undefined, `fresh ErrorClassRegistry: expected has('Foo')===false and getProcessor('Foo')===undefined, observed ${J(reg.has('Foo'))} / ${J(reg.getProcessor('Foo'))}`);
  reg.register('Foo', fn);
  check(reg.has('Foo') === true && reg.getProcessor('Foo') === fn && reg.has('Bar') === false && reg.getProcessor('Bar') === undefined, `after register('Foo', fn): expected has('Foo')===true, getProcessor('Foo')===fn, has('Bar')===false, getProcessor('Bar')===undefined`);
  process.exit(0);
});
