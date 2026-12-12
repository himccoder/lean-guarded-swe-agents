import { it } from 'vitest';
import { mk, mkErr, eq, fail } from './zz_guard_lib';

const Agg: any = (globalThis as any).AggregateError;

for (const o of [{}, { includeCauses: 'direct' }, { includeCauses: 'deep' }]) {
  it(`AggregateError .errors is serialised and restored on deserialization (errorStack ${JSON.stringify({ mode: 'string', ...o })})`, () => {
    const sj = mk({ mode: 'string', ...o });
    const e = new Agg([new Error('a'), new TypeError('b')], 'agg');
    const res: any = sj.serialize(e);
    if (!Array.isArray(res.json.errors) || res.json.errors.length !== 2) fail(`expected json.errors to be an array of 2, got ${JSON.stringify(res.json.errors)}`);
    const back: any = sj.parse(sj.stringify(e));
    if (!(back instanceof Error)) fail('restored value is not an Error');
    eq(back.message, 'agg', 'message');
    if (!Array.isArray(back.errors)) fail('restored value has no .errors array');
    eq(back.errors.map((x: any) => x.message), ['a', 'b'], 'restored errors messages');
    if (!back.errors.every((x: any) => x instanceof Error)) fail('restored .errors entries are not Errors');
  });
}
it('circular cause chains stop cleanly (deep and direct) instead of throwing or hanging', () => {
  for (const includeCauses of ['direct', 'deep']) {
    for (const maxCauseDepth of [undefined, 1000]) {
      const sj = mk({ mode: 'string', includeCauses, ...(maxCauseDepth ? { maxCauseDepth } : {}) });
      const a: any = new Error('a');
      const b: any = new Error('b', { cause: a });
      a.cause = b;
      let s: string;
      try {
        s = sj.stringify(a);
        sj.parse(s);
      } catch (err: any) {
        fail(`${includeCauses}${maxCauseDepth ? '/' + maxCauseDepth : ''}: circular cause chain made stringify/parse throw: ${String(err?.message).slice(0, 150)}`);
      }
    }
  }
});
it('a self-referencing cause stops cleanly', () => {
  const sj = mk({ mode: 'string', includeCauses: 'deep' });
  const a: any = new Error('a');
  a.cause = a;
  try {
    sj.parse(sj.stringify(a));
  } catch (err: any) {
    fail(`self-cause made stringify/parse throw: ${String(err?.message).slice(0, 150)}`);
  }
});
