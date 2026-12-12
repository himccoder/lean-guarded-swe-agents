import { matchEach, P } from '../src';

describe('matchEach collects every matching handler in declaration order', () => {
  it('returns all results, not just the first', () => {
    const input = 'a' as 'a' | 'b' | 'c';
    const r = matchEach(input)
      .with('a', () => 1)
      .with(P.string, () => 2)
      .with('b', () => 3)
      .with('a', 'c', () => 4)
      .run();
    expect(r).toEqual([1, 2, 4]);
  });

  it('every .with accepts patterns of the ORIGINAL input type (same literal twice)', () => {
    const input = 'a' as 'a' | 'b';
    const r = matchEach(input)
      .with('a', () => 'first')
      .with('a', () => 'second')
      .with('b', () => 'third')
      .exhaustive();
    expect(r).toEqual(['first', 'second']);
  });

  it('a handler returning undefined/falsy still counts as a match', () => {
    const r = matchEach(1 as number)
      .with(1, () => undefined)
      .with(1, () => 0)
      .with(2, () => 'no')
      .run();
    expect(r).toEqual([undefined, 0]);
  });

  it('handlers of non-matching clauses are not called, matching ones called exactly once', () => {
    const calls: string[] = [];
    matchEach(1 as number)
      .with(1, () => calls.push('x'))
      .with(2, () => calls.push('y'))
      .with(P.number, () => calls.push('z'))
      .run();
    expect(calls).toEqual(['x', 'z']);
  });
});
