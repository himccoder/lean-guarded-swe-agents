import { it } from 'vitest';
import { SuperJSON, mk, mkErr, eq, fail, rootAnn } from './zz_guard_lib';

const S = 'Error: boom\n    at a (/x/src/a.ts:1:1)\n    at b (/x/src/b.ts:2:2)';
const FR = [{ raw: 'Error: boom' }, { raw: 'at a (/x/src/a.ts:1:1)' }, { raw: 'at b (/x/src/b.ts:2:2)' }];
const mkSj = (o: any = {}) => {
  const sj = mk({ mode: 'frames', ...o });
  sj.allowErrorProps('stackFrames');
  return sj;
};

it("frames mode: annotation 'Error/frames'; stackFrames is an array of {raw}; header is the first entry; whitespace trimmed", () => {
  const res: any = mkSj().serialize(mkErr('boom', S));
  eq(rootAnn(res), 'Error/frames', 'annotation');
  eq(res.json.stackFrames, FR, 'json.stackFrames');
});

it('frames mode: trimLeadingWhitespace:false keeps indentation in raw', () => {
  const res: any = mkSj({ trimLeadingWhitespace: false }).serialize(mkErr('boom', S));
  eq(
    res.json.stackFrames,
    [{ raw: 'Error: boom' }, { raw: '    at a (/x/src/a.ts:1:1)' }, { raw: '    at b (/x/src/b.ts:2:2)' }],
    'json.stackFrames'
  );
});

it("frames mode: stackFrames is not serialised when 'stackFrames' is not allowed", () => {
  const sj = mk({ mode: 'frames' });
  const res: any = sj.serialize(mkErr('boom', S));
  if (res.json.stackFrames !== undefined) fail(`expected no json.stackFrames but got ${JSON.stringify(res.json.stackFrames)}`);
});

const containers: [string, (e: any) => any, (r: any) => any][] = [
  ['bare Error', e => e, r => r],
  ['array', e => [e], r => r[0]],
  ['object', e => ({ k: { e } }), r => r.k.e],
  ['Map value', e => new Map([['k', e]]), r => r.get('k')],
  ['Set member', e => new Set([e]), r => [...r][0]],
  ['Map inside Set inside array', e => [new Set([new Map([['k', e]])])], r => [...r[0]][0].get('k')],
];
for (const [label, wrap, unwrap] of containers) {
  it(`frames mode round trip inside ${label}: restored Error has the same stackFrames`, () => {
    const sj = mkSj();
    const back = unwrap(sj.parse(sj.stringify(wrap(mkErr('boom', S)))));
    if (!(back instanceof Error)) fail('restored value is not an Error');
    eq(back.message, 'boom', 'message');
    eq(back.stackFrames, FR, 'restored stackFrames');
  });
}
