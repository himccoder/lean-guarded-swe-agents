import fs from 'node:fs';
import url from 'node:url';
const shared = process.env.GUARD_SHARED;
export const fail = (...lines) => { console.log(lines.join('\n')); process.exit(1); };
export const noinfo = (...lines) => { console.log('NO INFO: ' + lines.join('\n')); process.exit(2); };
export const check = (cond, ...msg) => { if (!cond) fail(...msg); };
export const J = v => { try { return JSON.stringify(v); } catch { return String(v); } };
export const eq = (a, b) => J(a) === J(b);
export async function load() {
  if (!fs.existsSync(shared + '/build_ok')) noinfo('build of /app/src did not produce lib/index.js; see ' + shared + '/tsc.log');
  const m = await import(url.pathToFileURL(shared + '/lib/index.js'));
  return m.default ?? m.SuperJSON;
}
export async function loadMod(name) {
  return import(url.pathToFileURL(shared + '/lib/' + name));
}
export function withStack(msg, stack, Cls = Error, opts) {
  const e = new Cls(msg, opts);
  e.stack = stack;
  return e;
}
export const rt = (sj, v) => sj.parse(sj.stringify(v));
export function run(main) {
  main().catch(e => noinfo('probe scenario threw: ' + (e && e.stack ? String(e.stack).split('\n').slice(0, 3).join(' | ') : e)));
}
// make an instance with the given errorStack option and allowed props
export function mk(SuperJSON, errorStack, ...props) {
  const sj = new SuperJSON(errorStack === undefined ? {} : { errorStack });
  if (props.length) sj.allowErrorProps(...props);
  return sj;
}
export const ann = res => res.meta && res.meta.values && (Array.isArray(res.meta.values) ? res.meta.values[0] : res.meta.values);
// serialize one error in string or frames mode, return processed lines
export function lines(SuperJSON, opts, stack, mode) {
  const sj = mk(SuperJSON, { mode, ...opts }, 'stack', 'stackFrames');
  const r = sj.serialize(withStack('boom', stack));
  if (mode === 'string') return typeof r.json.stack === 'string' ? r.json.stack.split('\n') : r.json.stack;
  return Array.isArray(r.json.stackFrames) ? r.json.stackFrames.map(f => f && f.raw) : r.json.stackFrames;
}
