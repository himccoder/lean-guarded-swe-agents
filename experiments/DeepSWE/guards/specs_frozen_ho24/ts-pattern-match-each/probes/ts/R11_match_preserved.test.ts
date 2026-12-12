import { match, P, isMatching, NonExhaustiveError } from '../src';

describe('existing match() behaviour is unchanged', () => {
  it('still short-circuits on the first matching pattern', () => {
    const second = jest.fn(() => 'second');
    const r = match(1 as number)
      .with(1, () => 'first')
      .with(P.number, second)
      .run();
    expect(r).toBe('first');
    expect(second).not.toHaveBeenCalled();
  });

  it('exhaustive / otherwise / when / returnType / narrow / select keep returning single values', () => {
    const input = 'a' as 'a' | 'b';
    expect(match(input).with('a', () => 1).with('b', () => 2).exhaustive()).toBe(1);
    expect(match(input).with('b', () => 2).otherwise(() => 0)).toBe(0);
    expect(match(3 as number).when((n) => n > 2, (n) => n).otherwise(() => 0)).toBe(3);
    expect(match(3 as number).returnType<string>().with(3, () => 'x').run()).toBe('x');
    expect(match({ k: 1 } as { k?: 1 | 2 }).with({ k: P.nullish.optional() }, () => 0).narrow().with({ k: 1 }, () => 1).otherwise(() => 9)).toBe(1);
    expect(match({ a: 1 }).with({ a: P.select() }, (s) => s).run()).toBe(1);
    expect(match('a' as 'a' | 'b').with('a', 'b', () => 7).exhaustive((() => 0) as any)).toBe(7);
  });

  it('still throws NonExhaustiveError, and match has no matchEach-style array results', () => {
    expect(() => match(1 as number).with(2, () => 'x').run()).toThrow(NonExhaustiveError);
    expect(match(1 as number).with(1, () => 'x').with(1, () => 'y').run()).toBe('x');
    expect(isMatching({ a: P.number }, { a: 1 })).toBe(true);
  });
});
