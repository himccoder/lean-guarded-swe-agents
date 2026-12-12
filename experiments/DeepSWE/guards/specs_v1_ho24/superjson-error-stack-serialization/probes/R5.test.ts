import { it } from 'vitest';
import { mk, mkErr, eq, fail, rootAnn } from './zz_guard_lib';

const S = 'TypeError: see http://example.com now\n    at a (/x/src/a.ts:1:1)\n    at b (/x/src/b.ts:2:2)';
const PROC = 'TypeError: see [redacted] now\nat a (/x/src/a.ts:1:1)\nat b (/x/src/b.ts:2:2)';
const mkE = (name: string) => mkErr('see http://example.com now', S, name);

function sjOf(mode: string, classFilter?: any) {
  const o: any = { mode, sanitizeMessage: true };
  if (classFilter !== undefined) o.classFilter = classFilter;
  const sj = mk(o);
  sj.allowErrorProps('stack', 'stackFrames');
  return sj;
}

for (const mode of ['string', 'frames']) {
  const ann = mode === 'string' ? 'Error/stack' : 'Error/frames';
  it(`${mode} mode, classFilter ['TypeError']: matching name gets '${ann}', processed stack and sanitised message`, () => {
    const res: any = sjOf(mode, ['TypeError']).serialize(mkE('TypeError'));
    eq(rootAnn(res), ann, 'annotation');
    eq(res.json.message, 'see [redacted] now', 'message');
    if (mode === 'string') eq(res.json.stack, PROC, 'json.stack');
    else eq(res.json.stackFrames?.[1], { raw: 'at a (/x/src/a.ts:1:1)' }, 'json.stackFrames[1]');
  });
  it(`${mode} mode, classFilter ['TypeError']: a non-matching name gets annotation 'Error', no sanitization, no processing`, () => {
    const res: any = sjOf(mode, ['TypeError']).serialize(mkE('RangeError'));
    eq(rootAnn(res), 'Error', 'annotation');
    eq(res.json.message, 'see http://example.com now', 'message must stay unsanitised');
    if (res.json.stack !== undefined && res.json.stack !== S) fail(`stack of a filtered-out class must be unprocessed, got ${JSON.stringify(res.json.stack)}`);
    if (res.json.stackFrames !== undefined) fail('filtered-out class must not get stackFrames');
  });
  for (const [label, cf] of [['omitted', undefined], ['empty array', []]] as const) {
    it(`${mode} mode, classFilter ${label}: all errors are processed`, () => {
      const res: any = sjOf(mode, cf).serialize(mkE('RangeError'));
      eq(rootAnn(res), ann, 'annotation');
      eq(res.json.message, 'see [redacted] now', 'message');
    });
  }
}
it("classFilter matches on the error's .name (a real TypeError instance)", () => {
  const e: any = new TypeError('see http://example.com now');
  e.stack = S;
  const res: any = sjOf('string', ['TypeError']).serialize(e);
  eq(rootAnn(res), 'Error/stack', 'annotation');
});
it('classFilter miss still round-trips as a plain Error', () => {
  const sj = sjOf('string', ['TypeError']);
  const back: any = sj.parse(sj.stringify(mkE('RangeError')));
  if (!(back instanceof Error)) fail('not an Error');
  eq([back.name, back.message], ['RangeError', 'see http://example.com now'], 'name/message');
});
