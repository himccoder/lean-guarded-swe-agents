import { matchEach, P } from '../src';

describe('matchEach selections are independent per clause and per call', () => {
  type In = { a: number; b: string };

  it('named selections of one clause do not leak into another clause (direct)', () => {
    const r = matchEach({ a: 1, b: 'x' } as In)
      .with({ a: P.select('first') }, (s) => s)
      .with({ a: P.select('leak'), b: 'zzz' }, () => 'never') // selects, then fails
      .with({ b: P.select('second') }, (s) => s)
      .with({ a: P.select() }, (s) => s)
      .with({ a: 1 }, (s) => s)
      .with({ a: P.select('p'), b: P.select('q') }, (s) => s)
      .run();
    expect(r).toStrictEqual([{ first: 1 }, { second: 'x' }, 1, { a: 1, b: 'x' }, { p: 1, q: 'x' }]);
  });

  it('compiled functions give independent selections across calls', () => {
    const f = matchEach<In, unknown>()
      .with({ a: P.select('x'), b: 'nope' }, () => 'never')
      .with({ a: P.select('x') }, (s) => s)
      .with({ b: P.select('y') }, (s) => s)
      .toFunction();
    const r1 = f({ a: 1, b: 'one' });
    const r2 = f({ a: 2, b: 'two' });
    const r3 = f({ a: 1, b: 'one' });
    expect(r1).toStrictEqual([{ x: 1 }, { y: 'one' }]);
    expect(r2).toStrictEqual([{ x: 2 }, { y: 'two' }]);
    expect(r3).toStrictEqual(r1);
    expect(r1[0]).not.toBe(r2[0]);
    expect(r1).toStrictEqual([{ x: 1 }, { y: 'one' }]); // earlier result untouched by later calls
  });

  it('same for toPartialFunction and toExhaustiveFunction', () => {
    const p = matchEach<In, unknown>().with({ a: P.select('x') }, (s) => s).toPartialFunction();
    const first = p({ a: 1, b: '' });
    const second = p({ a: 2, b: '' });
    expect(first).toStrictEqual([{ x: 1 }]);
    expect(second).toStrictEqual([{ x: 2 }]);
    const e = matchEach<In, unknown>().with({ a: P.select('x') }, (s) => s).with({ b: P.select('y') }, (s) => s).toExhaustiveFunction();
    expect(e({ a: 1, b: 'u' })).toStrictEqual([{ x: 1 }, { y: 'u' }]);
    expect(e({ a: 2, b: 'v' })).toStrictEqual([{ x: 2 }, { y: 'v' }]);
  });
});
