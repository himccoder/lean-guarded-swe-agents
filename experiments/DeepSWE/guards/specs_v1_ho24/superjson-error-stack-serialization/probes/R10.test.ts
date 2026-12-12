import { it } from 'vitest';
import { mk, mkErr, eq, fail } from './zz_guard_lib';

const STK = 'Error: x\n    at a (/x/a.ts:1:1)';
function chain(n: number, tail?: any): any {
  let c: any = tail;
  for (let i = n - 1; i >= 0; i--) c = new Error('e' + i, c === undefined ? undefined : { cause: c });
  return c;
}
const rt = (o: any, e: any) => {
  const sj = mk({ mode: 'string', ...o });
  return sj.parse(sj.stringify(e)) as any;
};
const depth = (e: any) => {
  let n = 0;
  for (let c = e.cause; c !== undefined && n < 100; c = c.cause) n++;
  return n;
};

it("includeCauses omitted or 'none': the cause is not serialised", () => {
  for (const o of [{}, { includeCauses: 'none' }]) {
    const sj = mk({ mode: 'string', ...o });
    const res: any = sj.serialize(chain(3));
    if (res.json.cause !== undefined) fail(`${JSON.stringify(o)}: expected no cause in json, got ${JSON.stringify(res.json.cause)}`);
    const back: any = sj.parse(sj.stringify(chain(3)));
    eq(back.cause, undefined, `${JSON.stringify(o)}: deserialised cause`);
  }
});
it("includeCauses 'direct': keeps only the immediate cause", () => {
  const back = rt({ includeCauses: 'direct' }, chain(4));
  eq(back.message, 'e0', 'message');
  eq(back.cause?.message, 'e1', 'direct cause');
  eq(back.cause?.cause, undefined, 'cause of the cause must be dropped');
});
it("includeCauses 'deep': keeps the whole chain (default maxCauseDepth 16)", () => {
  const back = rt({ includeCauses: 'deep' }, chain(5));
  eq([back.cause?.message, back.cause?.cause?.message, back.cause?.cause?.cause?.message, back.cause?.cause?.cause?.cause?.message], ['e1', 'e2', 'e3', 'e4'], 'chain');
});
it("includeCauses 'deep' with a 30-link chain and default maxCauseDepth: about 16 causes kept (15 to 16)", () => {
  const n = depth(rt({ includeCauses: 'deep' }, chain(30)));
  if (n < 15 || n > 16) fail(`expected 15..16 causes kept with default maxCauseDepth 16, got ${n}`);
});
it("includeCauses 'deep' with maxCauseDepth 2: at most 2 causes kept, at least 1", () => {
  const n = depth(rt({ includeCauses: 'deep', maxCauseDepth: 2 }, chain(6)));
  if (n < 1 || n > 2) fail(`expected 1..2 causes kept with maxCauseDepth 2, got ${n}`);
});
it("includeCauses 'deep' with a non-integer maxCauseDepth falls back to includeCauses 'none'", () => {
  for (const m of ['x', 1.5, '3', null, NaN]) {
    const back = rt({ includeCauses: 'deep', maxCauseDepth: m }, chain(4));
    if (back.cause !== undefined) fail(`maxCauseDepth=${JSON.stringify(m)}: expected no cause (fallback to none) but got cause "${back.cause?.message}"`);
  }
});
it('non-Error causes are dropped (string, number, plain object) for direct and deep', () => {
  for (const includeCauses of ['direct', 'deep']) {
    for (const c of ['a string', 42, { message: 'plain object' }]) {
      const back = rt({ includeCauses }, new Error('top', { cause: c }));
      if (back.cause !== undefined) fail(`${includeCauses}: non-Error cause ${JSON.stringify(c)} should be dropped, got ${JSON.stringify(back.cause)}`);
    }
    const back = rt({ includeCauses }, new Error('top', { cause: new Error('mid', { cause: 'leaf string' }) }));
    if (includeCauses === 'deep') eq([back.cause?.message, back.cause?.cause], ['mid', undefined], 'deep: Error cause kept, string leaf dropped');
  }
});
