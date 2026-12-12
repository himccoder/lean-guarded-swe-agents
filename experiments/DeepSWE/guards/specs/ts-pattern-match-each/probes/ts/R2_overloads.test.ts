import { matchEach, P } from '../src';

describe('matchEach .with / .when overloads', () => {
  it('single, multi (2 and 4 patterns), guard and when variants all contribute', () => {
    const n = 5 as number;
    const r = matchEach(n)
      .with(P.number, (x) => `num${x}`)
      .with(P.number, (x) => x > 3, (_s, v) => `big${v}`)
      .with(P.number, (x) => x > 10, () => 'huge')
      .with(1, 2, () => 'two-patterns-no')
      .with(4, 5, () => 'two-patterns-yes')
      .with(1, 2, 3, () => 'many-no')
      .with(6, 7, 5, 8, () => 'many-yes')
      .when((v) => v % 2 === 1, (v) => `odd${v}`)
      .when((v) => v > 100, () => 'when-no')
      .run();
    expect(r).toEqual(['num5', 'big5', 'two-patterns-yes', 'many-yes', 'odd5']);
  });

  it('single-pattern handler receives (selection, value)', () => {
    const r = matchEach({ x: 1, y: 'a' } as { x: number; y: string })
      .with({ x: P.select() }, (sel, v) => [sel, v.y])
      .run();
    expect(r).toEqual([[1, 'a']]);
  });

  it('type-guard predicate variant', () => {
    const input = 5 as number | string;
    const r = matchEach(input)
      .with(P.any, (v): v is number => typeof v === 'number', (v) => v + 1)
      .with(P.any, (v): v is string => typeof v === 'string', (v) => v.length)
      .run();
    expect(r).toEqual([6]);
  });
});
