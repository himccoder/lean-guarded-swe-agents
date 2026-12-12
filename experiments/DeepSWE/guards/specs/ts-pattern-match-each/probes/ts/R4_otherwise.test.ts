import { matchEach, P } from '../src';

describe('matchEach .otherwise()', () => {
  it('returns [handler(value)] when nothing matched, and never throws', () => {
    const input = 'c' as 'a' | 'b';
    const r = matchEach(input)
      .with('a', () => 'A')
      .with('b', () => 'B')
      .otherwise((v) => `default:${v}`);
    expect(r).toEqual(['default:c']);
  });

  it('with no clauses at all returns [handler(value)]', () => {
    expect(matchEach(1 as number).otherwise((v) => v * 2)).toEqual([2]);
  });

  it('returns all matches and does NOT include or call the default when something matched', () => {
    const dflt = jest.fn(() => 'default');
    const r = matchEach(1 as number)
      .with(1, () => 'a')
      .with(2, () => 'b')
      .with(P.number, () => 'c')
      .otherwise(dflt);
    expect(r).toEqual(['a', 'c']);
    expect(dflt).not.toHaveBeenCalled();
  });

  it('a match whose handler returns undefined still counts as matched', () => {
    const r = matchEach(1 as number)
      .with(1, () => undefined)
      .otherwise(() => 'default');
    expect(r).toEqual([undefined]);
  });
});
