import { it } from 'vitest';
import { mk, mkErr, eq } from './zz_guard_lib';

const H = 'Error: boom';
const L = {
  t: 'at a (/app/src/transformer.ts:1:1)',
  p: 'at b (/app/src/plainer.ts:2:2)',
  i: 'at c (/app/src/index.ts:3:3)',
  n: 'at d (node:internal/process/task_queues:4:4)',
  o: 'at e (/app/src/other.ts:5:5)',
  test: 'at f (/app/src/index.test.ts:6:6)',
};
const stack = (h = H) => [h, ...Object.values(L).map(l => '    ' + l)].join('\n');
const str = (o: any, h?: string) => {
  const sj = mk({ mode: 'string', ...o });
  sj.allowErrorProps('stack');
  return (sj.serialize(mkErr('boom', stack(h))) as any).json.stack.split('\n');
};
const frm = (o: any, h?: string) => {
  const sj = mk({ mode: 'frames', ...o });
  sj.allowErrorProps('stackFrames');
  return (sj.serialize(mkErr('boom', stack(h))) as any).json.stackFrames.map((f: any) => f.raw);
};
const all = [H, ...Object.values(L)];
const without = (...ks: (keyof typeof L)[]) => [H, ...ks.length ? Object.entries(L).filter(([k]) => !ks.includes(k as any)).map(([, v]) => v) : Object.values(L)];

const table: [any, string[]][] = [
  [{}, all],
  [{ stripInternalFrames: 'none' }, all],
  [{ stripInternalFrames: 'bogus' }, all],
  [{ stripInternalFrames: 'node' }, without('n')],
  [{ stripInternalFrames: 'superjson' }, without('t', 'p', 'i')],
  [{ stripInternalFrames: 'node_and_superjson' }, without('t', 'p', 'i', 'n')],
];
for (const [o, want] of table) {
  it(`string mode stripInternalFrames=${JSON.stringify(o.stripInternalFrames)}: expected lines ${want.length}`, () => {
    eq(str(o), want, 'stack lines');
  });
  it(`frames mode stripInternalFrames=${JSON.stringify(o.stripInternalFrames)}: expected entries ${want.length}`, () => {
    eq(frm(o), want, 'frames raw');
  });
}
it('the header line is never removed, even if it contains an internal marker', () => {
  const h = 'Error: failed in node:internal and src/index.ts';
  const o = { stripInternalFrames: 'node_and_superjson' };
  eq(str(o, h)[0], h, 'string header');
  eq(frm(o, h)[0], h, 'frames header');
});
