import { it } from 'vitest';
import { SuperJSON, mk, mkErr, eq, fail, rootAnn } from './zz_guard_lib';
const S = "Error: boom\n    at foo (/x/src/a.ts:1:1)\r\n\tat bar (/x/src/b.ts:2:2)";

for (const [label, make] of [
  ['no options', () => new SuperJSON()],
  ['empty options', () => new SuperJSON({})],
  ['errorStack undefined', () => new SuperJSON({ errorStack: undefined } as any)],
] as const) {
  it(`omitting errorStack (${label}): Error serialises as before (name, message only, annotation 'Error')`, () => {
    const sj = make();
    const res: any = sj.serialize(mkErr('boom', S));
    eq(res.json, { name: 'Error', message: 'boom' }, 'json');
    eq(res.meta?.values, ['Error'], 'meta.values');
  });
  it(`omitting errorStack (${label}): allowed 'stack' is serialised verbatim and round-trips unchanged`, () => {
    const sj = make();
    sj.allowErrorProps('stack');
    const e = mkErr('boom', S);
    const res: any = sj.serialize(e);
    eq(res.json.stack, S, 'json.stack');
    eq(rootAnn(res), 'Error', 'annotation');
    const back: any = sj.deserialize(JSON.parse(JSON.stringify(res)));
    if (!(back instanceof Error)) fail('deserialised value is not an Error');
    eq(back.stack, S, 'deserialised stack');
    eq(back.message, 'boom', 'message');
  });
  it(`omitting errorStack (${label}): causes (Error and non-Error) are kept as before`, () => {
    const sj = make();
    const e: any = new Error('outer', { cause: new Error('inner', { cause: new Error('innermost') }) });
    const back: any = sj.parse(sj.stringify(e));
    eq([back.cause?.message, back.cause?.cause?.message], ['inner', 'innermost'], 'cause chain messages');
    const e2: any = new Error('outer2', { cause: 'plain string cause' });
    const back2: any = sj.parse(sj.stringify(e2));
    eq(back2.cause, 'plain string cause', 'string cause');
  });
}
