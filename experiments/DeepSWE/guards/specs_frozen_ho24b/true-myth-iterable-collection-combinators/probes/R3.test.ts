import { maybe, result, need, just, nothing, ok, err, isJustWith, isOkWith, isErrWith, show } from './support';

type Mod = { name: string; ns: any; good: (v: any) => any; bad: (tag: string) => any; isGoodWith: (r: any, v: any) => boolean; isBadWith: (r: any, tag: string) => boolean };
const mods: Mod[] = [
  { name: 'maybe', ns: maybe, good: just, bad: () => nothing(), isGoodWith: isJustWith, isBadWith: (r) => !!r && r.isNothing === true },
  { name: 'result', ns: result, good: ok, bad: (t) => err(t), isGoodWith: isOkWith, isBadWith: isErrWith },
];

function* gen<T>(xs: T[]) { for (const x of xs) yield x; }

for (const m of mods) {
  const seq = () => need(m.ns, m.name, 'sequence');
  const trav = () => need(m.ns, m.name, 'traverse');
  const wrapAll = (xs: number[]) => xs.map((x) => m.good(x));

  const inputs: [string, () => any, number[]][] = [
    ['empty array', () => [], []],
    ['array', () => wrapAll([1, 2, 3]), [1, 2, 3]],
    ['Set', () => new Set(wrapAll([4, 5])), [4, 5]],
    ['generator', () => gen(wrapAll([6, 7, 8])), [6, 7, 8]],
    ['custom iterable', () => ({ [Symbol.iterator]: () => ({ i: 0, next() { return this.i < 2 ? { done: false, value: m.good(this.i++ + 10) } : { done: true, value: undefined }; } }) }), [10, 11]],
  ];
  for (const [label, mk, expected] of inputs) {
    test(`${m.name}.sequence of ${label}: all successes -> wrapped array in order`, () => {
      const r = seq()(mk());
      if (!m.isGoodWith(r, expected)) throw new Error(`${m.name}.sequence(${label} of successes ${JSON.stringify(expected)}) expected success wrapping ${JSON.stringify(expected)}, got ${show(r)}`);
    });
  }
  test(`${m.name}.sequence: failure in the middle -> that failure (first one)`, () => {
    const r = seq()([m.good(1), m.bad('first'), m.good(3), m.bad('second')]);
    if (!m.isBadWith(r, 'first')) throw new Error(`${m.name}.sequence([ok1, failure 'first', ok3, failure 'second']) expected the first failure, got ${show(r)}`);
  });
  test(`${m.name}.sequence: failure as the first / last item`, () => {
    const a = seq()([m.bad('x'), m.good(2)]);
    const b = seq()([m.good(1), m.bad('y')]);
    if (!m.isBadWith(a, 'x') || !m.isBadWith(b, 'y')) throw new Error(`${m.name}.sequence with a failure first/last expected that failure, got ${show(a)} and ${show(b)}`);
  });

  const fn = (x: number) => (x < 0 ? m.bad('neg' + x) : m.good(x * 2));
  const tInputs: [string, () => any][] = [
    ['empty array', () => []],
    ['array', () => [1, 2, 3]],
    ['Set', () => new Set([1, 2, 3])],
    ['generator', () => gen([1, 2, 3])],
  ];
  for (const [label, mk] of tInputs) {
    const expected = Array.from(mk()).map((x: any) => x * 2);
    test(`${m.name}.traverse(items, fn) and traverse(fn)(items) on ${label}: all successes`, () => {
      const r1 = trav()(mk(), fn);
      if (!m.isGoodWith(r1, expected)) throw new Error(`${m.name}.traverse(${label}, x => success(x*2)) expected success wrapping ${JSON.stringify(expected)}, got ${show(r1)}`);
      const curried = trav()(fn);
      if (typeof curried !== 'function') throw new Error(`${m.name}.traverse(fn) expected to return a function (items) => result, got ${typeof curried}`);
      const r2 = curried(mk());
      if (!m.isGoodWith(r2, expected)) throw new Error(`${m.name}.traverse(fn)(${label}) expected success wrapping ${JSON.stringify(expected)}, got ${show(r2)}`);
    });
  }
  test(`${m.name}.traverse: first failing item (non-curried and curried)`, () => {
    const r1 = trav()([1, -2, 3, -4], fn);
    const r2 = trav()(fn)([1, -2, 3, -4]);
    for (const r of [r1, r2]) if (!m.isBadWith(r, 'neg-2')) throw new Error(`${m.name}.traverse([1,-2,3,-4], fn) expected the failure produced for -2, got ${show(r)}`);
  });
}
