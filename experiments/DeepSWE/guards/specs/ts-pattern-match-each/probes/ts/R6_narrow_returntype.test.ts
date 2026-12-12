import { matchEach, P } from '../src';
import { Equal, Expect } from '../src/types/helpers';

describe('matchEach .narrow() and .returnType()', () => {
  const fn = (input: { prop?: 1 | 2 | 3 }) =>
    matchEach(input)
      .with({ prop: P.nullish.optional() }, () => 'nullish')
      .narrow()
      .otherwise(({ prop }) => {
        type test = Expect<Equal<typeof prop, 1 | 2 | 3>>;
        return `p${prop}`;
      });

  it('narrow() does not change runtime results', () => {
    expect(fn({})).toEqual(['nullish']);
    expect(fn({ prop: 2 })).toEqual(['p2']);
  });

  const fn2 = (input: { prop?: 1 | 2 | 3 }) =>
    matchEach(input)
      .with({ prop: P.nullish.optional() }, () => 'nullish')
      .narrow()
      .with({ prop: 1 }, () => 'one')
      .with({ prop: 2 }, () => 'two')
      .with({ prop: 3 }, () => 'three')
      .exhaustive();

  it('after narrow(), exhaustiveness tracks the narrowed input', () => {
    expect(fn2({ prop: 2 })).toEqual(['two']);
    expect(fn2({})).toEqual(['nullish']);
  });

  it('.returnType<T>() constrains handler outputs and the result is T[]', () => {
    const r = matchEach(1 as number)
      .returnType<string>()
      .with(P.number, (n) => `n${n}`)
      .with(1, () => 'one')
      .run();
    const typed: string[] = r;
    expect(typed).toEqual(['n1', 'one']);

    matchEach(1 as number)
      .returnType<string>()
      // @ts-expect-error: handler must return a string
      .with(1, () => 42)
      .run();
  });
});
