import { it } from 'vitest';
import { mk, mkErr, eq } from './zz_guard_lib';

const S = 'Error: boom\n    at i (node:internal/a:1:1)\n    at b (/x/b.ts:2:2)\n    at c (/x/c.ts:3:3)\n    at d (/x/d.ts:4:4)';
const str = (o: any, s = S) => {
  const sj = mk({ mode: 'string', ...o });
  sj.allowErrorProps('stack');
  return (sj.serialize(mkErr('boom', s)) as any).json.stack;
};
const frm = (o: any, s = S) => {
  const sj = mk({ mode: 'frames', ...o });
  sj.allowErrorProps('stackFrames');
  return ((sj.serialize(mkErr('boom', s)) as any).json.stackFrames ?? []).map((f: any) => f.raw);
};

it('string mode: maxStackLines counts the header line (2 -> header + 1 frame; 1 -> header only; larger than stack -> everything)', () => {
  eq(str({ maxStackLines: 2 }), 'Error: boom\nat i (node:internal/a:1:1)', 'maxStackLines 2');
  eq(str({ maxStackLines: 1 }), 'Error: boom', 'maxStackLines 1');
  eq(str({ maxStackLines: 99 }).split('\n').length, 5, 'line count with maxStackLines 99');
});
it('frames mode: maxStackLines counts the header entry', () => {
  eq(frm({ maxStackLines: 2 }), ['Error: boom', 'at i (node:internal/a:1:1)'], 'maxStackLines 2');
  eq(frm({ maxStackLines: 1 }), ['Error: boom'], 'maxStackLines 1');
  eq(frm({ maxStackLines: 99 }).length, 5, 'entry count with maxStackLines 99');
});
it('string-mode order: maxStackLines is applied BEFORE stripInternalFrames (3 lines kept, then node:internal frame removed -> header + b)', () => {
  eq(str({ maxStackLines: 3, stripInternalFrames: 'node' }), 'Error: boom\nat b (/x/b.ts:2:2)', 'string stack');
});
it('frames-mode order: stripInternalFrames is applied BEFORE maxStackLines (strip, then keep 3 entries -> header, b, c)', () => {
  eq(frm({ maxStackLines: 3, stripInternalFrames: 'node' }), ['Error: boom', 'at b (/x/b.ts:2:2)', 'at c (/x/c.ts:3:3)'], 'frames');
});
it('string mode: trimLeadingWhitespace then maxStackLines work together and normalizeNewlines applies first (CRLF input)', () => {
  const crlf = S.replace(/\n/g, '\r\n');
  eq(str({ maxStackLines: 2, normalizeNewlines: true }, crlf), 'Error: boom\nat i (node:internal/a:1:1)', 'string');
  eq(frm({ maxStackLines: 2, normalizeNewlines: true }, crlf), ['Error: boom', 'at i (node:internal/a:1:1)'], 'frames');
});
