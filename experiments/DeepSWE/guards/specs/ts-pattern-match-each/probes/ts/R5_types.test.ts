import { matchEach, P } from '../src';

type Shape = { t: 'x'; n: number } | { t: 'y'; s: string };

// none of these functions are called: only their compile-time behaviour matters.
describe('matchEach compile-time exhaustiveness', () => {
  it('compiles when all cases are handled, errors otherwise', () => {
    const complete = (i: 'a' | 'b') =>
      matchEach(i).with('a', () => 1).with('b', () => 2).exhaustive();
    const completeMulti = (i: 'a' | 'b') =>
      matchEach(i).with('a', 'b', () => 1).exhaustive();
    const completeObj = (i: Shape) =>
      matchEach(i).with({ t: 'x' }, () => 1).with({ t: 'y' }, () => 2).exhaustive();
    const completeWithOverlap = (i: 'a' | 'b') =>
      matchEach(i).with('a', () => 1).with(P.string, () => 2).with('b', () => 3).exhaustive();
    const completeWithTap = (i: 'a' | 'b') =>
      matchEach(i).with('a', () => 1).tap(() => {}).with('b', () => 2).exhaustive();
    const completeWithFallback = (i: 'a' | 'b') =>
      matchEach(i).with('a', () => 1).with('b', () => 2).exhaustive(() => 0);
    const completeFn = matchEach<'a' | 'b', number>().with('a', () => 1).with('b', () => 2).toExhaustiveFunction();

    const incomplete = (i: 'a' | 'b') => {
      const m = matchEach(i).with('a', () => 1);
      // @ts-expect-error: 'b' is not handled
      return m.exhaustive();
    };
    const incompleteObj = (i: Shape) => {
      const m = matchEach(i).with({ t: 'x' }, () => 1);
      // @ts-expect-error: { t: 'y' } is not handled
      return m.exhaustive();
    };
    const incompleteAfterTap = (i: 'a' | 'b') => {
      const m = matchEach(i).with('a', () => 1).tap(() => {});
      // @ts-expect-error: 'b' is not handled
      return m.exhaustive();
    };
    const incompleteFn = () => {
      const m = matchEach<'a' | 'b', number>().with('a', () => 1);
      // @ts-expect-error: 'b' is not handled
      return m.toExhaustiveFunction();
    };

    // non-exhaustive terminal methods stay allowed
    const ok1 = (i: 'a' | 'b') => matchEach(i).with('a', () => 1).run();
    const ok2 = (i: 'a' | 'b') => matchEach(i).with('a', () => 1).otherwise(() => 0);
    const ok3 = matchEach<'a' | 'b', number>().with('a', () => 1).toFunction();
    const ok4 = matchEach<'a' | 'b', number>().with('a', () => 1).toPartialFunction();

    expect(complete('a')).toEqual([1]);
    expect(completeMulti('b')).toEqual([1]);
    expect(completeObj({ t: 'y', s: '' })).toEqual([2]);
    expect(completeWithOverlap('a')).toEqual([1, 2]);
    expect(completeWithTap('b')).toEqual([2]);
    expect(completeWithFallback('a')).toEqual([1]);
    expect(completeFn('b')).toEqual([2]);
    expect([ok1('a'), ok2('b'), ok3('a'), ok4('b')]).toEqual([[1], [0], [1], undefined]);
    void [incomplete, incompleteObj, incompleteAfterTap, incompleteFn];
  });
});
