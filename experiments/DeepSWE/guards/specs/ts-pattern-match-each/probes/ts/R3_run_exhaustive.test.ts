import { matchEach, NonExhaustiveError, P } from '../src';

describe('matchEach .run() / .exhaustive()', () => {
  const none = () => 'c' as any as 'a' | 'b';

  it('.run() throws NonExhaustiveError when nothing matched', () => {
    expect(() => matchEach(none()).with('a', () => 1).with('b', () => 2).run()).toThrow(NonExhaustiveError);
  });

  it('.exhaustive() throws NonExhaustiveError when nothing matched at runtime', () => {
    expect(() => matchEach(none()).with('a', () => 1).with('b', () => 2).exhaustive()).toThrow(NonExhaustiveError);
  });

  it('.exhaustive(fallback) returns [fallback(value)] when nothing matched', () => {
    const r = matchEach(none())
      .with('a', () => 'A')
      .with('b', () => 'B')
      .exhaustive((v) => `fallback:${String(v)}`);
    expect(r).toEqual(['fallback:c']);
  });

  it('.exhaustive(fallback) does not call the fallback and returns all matches when something matched', () => {
    const fb = jest.fn(() => 'fb');
    const r = matchEach('a' as 'a' | 'b')
      .with('a', () => 'A1')
      .with('a', () => 'A2')
      .with('b', () => 'B')
      .exhaustive(fb);
    expect(r).toEqual(['A1', 'A2']);
    expect(fb).not.toHaveBeenCalled();
  });

  it('.run() and .exhaustive() return arrays of all matches', () => {
    const mk = () =>
      matchEach(1 as number)
        .with(1, () => 'x')
        .with(P.number, () => 'y');
    expect(mk().run()).toEqual(['x', 'y']);
    expect(mk().otherwise(() => 'd')).toEqual(['x', 'y']);
  });
});
