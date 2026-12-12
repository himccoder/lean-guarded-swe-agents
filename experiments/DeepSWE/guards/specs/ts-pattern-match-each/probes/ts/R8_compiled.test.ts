import { matchEach, NonExhaustiveError, P } from '../src';

describe('matchEach compiled functions', () => {
  type In = number | string;
  const clauses = () =>
    matchEach<In, string>()
      .with(P.number, (n) => `n${n}`)
      .with(P.string, (s) => `s${s}`)
      .with(P.number, (n) => n > 1, () => 'big')
      .when((v) => v === 'z', () => 'zed');

  it('.toFunction() returns all matches per call and throws NonExhaustiveError if none', () => {
    const f = clauses().toFunction();
    expect(f(2)).toEqual(['n2', 'big']);
    expect(f(1)).toEqual(['n1']);
    expect(f('z')).toEqual(['sz', 'zed']);
    expect(f('q')).toEqual(['sq']);
    const g = matchEach<In, string>().with(1, () => 'one').toFunction();
    expect(g(1)).toEqual(['one']);
    expect(() => g(2)).toThrow(NonExhaustiveError);
    expect(g(1)).toEqual(['one']); // still usable after throwing
  });

  it('.toExhaustiveFunction() behaves like toFunction at runtime', () => {
    const f = matchEach<'a' | 'b', number>().with('a', () => 1).with(P.string, () => 2).with('b', () => 3).toExhaustiveFunction();
    expect(f('a')).toEqual([1, 2]);
    expect(f('b')).toEqual([2, 3]);
    expect(() => f(5 as any)).toThrow(NonExhaustiveError);
  });

  it('.toPartialFunction() returns undefined when nothing matches and never throws', () => {
    const f = matchEach<In, string>().with(1, () => 'one').with(P.number, (n) => n > 0, () => 'pos').toPartialFunction();
    expect(f(1)).toEqual(['one', 'pos']);
    expect(f(5)).toEqual(['pos']);
    expect(f(-3)).toBeUndefined();
    expect(f('str')).toBeUndefined();
    expect(f(1)).toEqual(['one', 'pos']);
  });

  it('a handler returning undefined still counts as a match in compiled functions', () => {
    const f = matchEach<number, undefined>().with(1, () => undefined).toPartialFunction();
    expect(f(1)).toEqual([undefined]);
    expect(f(2)).toBeUndefined();
  });

  it('tap callbacks run inside every compiled-function flavour, on every call', () => {
    const seen: string[][] = [[], [], []];
    const mk = (i: number) =>
      matchEach<'a' | 'b', string>()
        .with('a', () => 'A')
        .tap((x: any) => seen[i].push(`1:${x}`))
        .with(P.string, () => 'S')
        .tap((x: any) => seen[i].push(`2:${x}`));
    const f1 = mk(0).toFunction();
    const f2 = matchEach<'a' | 'b', string>().with('a', () => 'A').with('b', () => 'B').tap((x: any) => seen[1].push(String(x))).toExhaustiveFunction();
    const f3 = mk(2).toPartialFunction();
    expect(f1('a')).toEqual(['A', 'S']);
    expect(seen[0].filter((s) => s.startsWith('1:'))).toEqual(['1:A']);
    expect(seen[0].filter((s) => s.startsWith('2:'))).toEqual(['2:A', '2:S']);
    f1('b');
    expect(seen[0].filter((s) => s.startsWith('2:'))).toEqual(['2:A', '2:S', '2:S']);
    expect(f2('b')).toEqual(['B']);
    expect(seen[1]).toEqual(['B']);
    expect(f3('a')).toEqual(['A', 'S']);
    expect(seen[2]).toEqual(['1:A', '2:A', '2:S']);
  });
});
