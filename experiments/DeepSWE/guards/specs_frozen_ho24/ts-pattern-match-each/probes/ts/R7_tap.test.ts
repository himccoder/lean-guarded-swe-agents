import { matchEach, P } from '../src';

describe('matchEach .tap()', () => {
  const build = (t0: any[], t1: any[], t2: any[], t3: any[]) =>
    matchEach(1 as number)
      .tap((r: any) => t0.push(r)) // before any clause: nothing collected yet
      .with(1, () => 'a')
      .with(2, () => 'never')
      .with(P.number, () => 'b')
      .tap((r: any) => t1.push(r))
      .with(1, 3, () => 'c')
      .when((v) => v === 1, () => 'd')
      .tap((r: any) => t2.push(r))
      .tap((r: any) => t3.push(r)); // stacked taps

  it('each tap point is called once per result collected so far, in declaration order', () => {
    const t0: any[] = [], t1: any[] = [], t2: any[] = [], t3: any[] = [];
    const r = build(t0, t1, t2, t3).run();
    expect(r).toEqual(['a', 'b', 'c', 'd']);
    expect(t0).toEqual([]);
    expect(t1).toEqual(['a', 'b']);
    expect(t2).toEqual(['a', 'b', 'c', 'd']);
    expect(t3).toEqual(['a', 'b', 'c', 'd']);
  });

  it('works with .exhaustive() and .otherwise() terminals', () => {
    const t0: any[] = [], t1: any[] = [], t2: any[] = [], t3: any[] = [];
    const r = build(t0, t1, t2, t3).exhaustive();
    expect(r).toEqual(['a', 'b', 'c', 'd']);
    expect(t1).toEqual(['a', 'b']);
    expect(t2).toEqual(['a', 'b', 'c', 'd']);
    const u0: any[] = [], u1: any[] = [], u2: any[] = [], u3: any[] = [];
    const r2 = build(u0, u1, u2, u3).otherwise(() => 'dflt');
    expect(r2).toEqual(['a', 'b', 'c', 'd']);
    expect(u1).toEqual(['a', 'b']);
    expect(u3).toEqual(['a', 'b', 'c', 'd']);
  });

  it('tap does not affect the results array, even if the callback returns a value', () => {
    const r = matchEach(1 as number)
      .with(1, () => 'a')
      .tap(() => 'ignored' as any)
      .with(P.number, () => 'b')
      .tap((x: any) => ({ x }) as any)
      .run();
    expect(r).toEqual(['a', 'b']);
  });

  it('tap returns something chainable with the full builder API', () => {
    const seen: any[] = [];
    const r = matchEach('a' as 'a' | 'b')
      .tap((x: any) => seen.push(x))
      .with('a', () => 1)
      .tap((x: any) => seen.push(x))
      .with('b', () => 2)
      .exhaustive();
    expect(r).toEqual([1]);
    expect(seen).toEqual([1]);
  });
});
