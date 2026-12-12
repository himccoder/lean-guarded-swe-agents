import { it } from 'vitest';
import { eq, fail } from './zz_guard_lib';

it("error-stack.js exports processStackString, processStackFrames, normalizeStackNewlines as functions", async () => {
  let m: any;
  try { m = await import('./error-stack.js'); } catch (e: any) { fail(`cannot import './error-stack.js': ${String(e?.message).split('\n')[0]}`); }
  for (const n of ['processStackString', 'processStackFrames', 'normalizeStackNewlines'])
    if (typeof m[n] !== 'function') fail(`error-stack.js has no named export function '${n}'`);
});
it("normalizeStackNewlines converts CRLF and CR to LF", async () => {
  const m: any = await import('./error-stack.js').catch(() => ({}));
  if (typeof m.normalizeStackNewlines !== 'function') fail("error-stack.js has no named export function 'normalizeStackNewlines'");
  eq(m.normalizeStackNewlines('a\r\nb\rc\nd'), 'a\nb\nc\nd', "normalizeStackNewlines('a\\r\\nb\\rc\\nd')");
});
it("error-options.js: normalizeErrorStackOptions returns undefined for non-object input and something for an object", async () => {
  let m: any;
  try { m = await import('./error-options.js'); } catch (e: any) { fail(`cannot import './error-options.js': ${String(e?.message).split('\n')[0]}`); }
  if (typeof m.normalizeErrorStackOptions !== 'function') fail("error-options.js has no named export function 'normalizeErrorStackOptions'");
  for (const v of [null, undefined, 'string', 'off', 42, true])
    if (m.normalizeErrorStackOptions(v) !== undefined) fail(`normalizeErrorStackOptions(${JSON.stringify(v)}) should be undefined`);
  const r = m.normalizeErrorStackOptions({ mode: 'string' });
  if (r === undefined || r === null || typeof r !== 'object') fail(`normalizeErrorStackOptions({mode:'string'}) should return an object, got ${JSON.stringify(r)}`);
});
it("error-sanitizer.js exports sanitizeMessage as a function", async () => {
  let m: any;
  try { m = await import('./error-sanitizer.js'); } catch (e: any) { fail(`cannot import './error-sanitizer.js': ${String(e?.message).split('\n')[0]}`); }
  if (typeof m.sanitizeMessage !== 'function') fail("error-sanitizer.js has no named export function 'sanitizeMessage'");
});
it("error-class-registry.js: ErrorClassRegistry has register/has/getProcessor", async () => {
  let m: any;
  try { m = await import('./error-class-registry.js'); } catch (e: any) { fail(`cannot import './error-class-registry.js': ${String(e?.message).split('\n')[0]}`); }
  if (typeof m.ErrorClassRegistry !== 'function') fail("error-class-registry.js has no named export class 'ErrorClassRegistry'");
  const r = new m.ErrorClassRegistry();
  eq([r.has('X'), r.getProcessor('X')], [false, undefined], 'empty registry has/getProcessor');
  const fn = (o: any) => o;
  r.register('X', fn);
  eq(r.has('X'), true, "has('X') after register");
  if (r.getProcessor('X') !== fn) fail("getProcessor('X') should return the registered function");
  eq(r.has('Y'), false, "has('Y')");
});
