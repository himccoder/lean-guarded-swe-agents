import { it } from 'vitest';
import { mk, mkErr, eq, fail, rootAnn } from './zz_guard_lib';
const S = "Error: boom\n    at foo (/x/src/a.ts:1:1)\r\n\tat bar (/x/src/b.ts:2:2)";

const cases: [string, any][] = [
  ["mode 'off'", { mode: 'off' }],
  ['errorStack given without mode', {}],
  ["invalid mode 'bogus'", { mode: 'bogus' }],
  ['non-string mode (5)', { mode: 5 }],
  ["string mode with maxStackLines 0", { mode: 'string', maxStackLines: 0 }],
  ["string mode with maxStackLines -1", { mode: 'string', maxStackLines: -1 }],
  ["string mode with maxStackLines 1.5", { mode: 'string', maxStackLines: 1.5 }],
  ["frames mode with maxStackLines 0", { mode: 'frames', maxStackLines: 0 }],
  ["frames mode with maxStackLines 2.5", { mode: 'frames', maxStackLines: 2.5 }],
];
for (const [label, opts] of cases) {
  it(`${label}: no stack data is serialised even though 'stack' and 'stackFrames' are allowed; annotation 'Error'`, () => {
    const sj = mk(opts);
    sj.allowErrorProps('stack', 'stackFrames');
    const res: any = sj.serialize(mkErr('boom', S));
    if (res.json.stack !== undefined) fail(`expected no json.stack but got ${JSON.stringify(res.json.stack)}`);
    if (res.json.stackFrames !== undefined) fail(`expected no json.stackFrames but got ${JSON.stringify(res.json.stackFrames)}`);
    eq(rootAnn(res), 'Error', 'annotation');
    eq([res.json.name, res.json.message], ['Error', 'boom'], 'name/message');
    const back: any = sj.parse(sj.stringify(mkErr('boom', S)));
    if (!(back instanceof Error) || back.message !== 'boom') fail('round trip did not give Error with message boom');
    if (back.stack !== undefined && back.stack === S) fail('deserialised error carries the original stack');
  });
}
