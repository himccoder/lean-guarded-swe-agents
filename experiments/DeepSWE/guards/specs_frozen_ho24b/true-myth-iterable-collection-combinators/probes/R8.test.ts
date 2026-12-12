import { maybe, result, need, just, nothing, ok, err, show } from './support';

// Elements may be plain values or Justs (the text only says failures are dropped); normalise.
const norm = (xs: any) => (Array.isArray(xs) ? xs.map((x: any) => (x && typeof x === 'object' && 'isJust' in x ? x.value : x)) : xs);
const same = (a: any, b: any) => JSON.stringify(a) === JSON.stringify(b);

test('maybe.compact drops Nothings silently, keeps order', () => {
  const compact = need(maybe, 'maybe', 'compact');
  const cases: [any[], any[]][] = [
    [[just(1), nothing(), just(3)], [1, 3]],
    [[nothing(), nothing()], []],
    [[], []],
    [[nothing(), just('a'), just('b'), nothing()], ['a', 'b']],
  ];
  for (const [input, want] of cases) {
    const got = norm(compact(input));
    if (!same(got, want)) throw new Error(`maybe.compact(${input.map(show).join(', ')}) expected ${JSON.stringify(want)}, got ${show(got)}`);
  }
});

test('maybe.filterMap(items, fn) and filterMap(fn)(items)', () => {
  const fm = need(maybe, 'maybe', 'filterMap');
  const seen: number[] = [];
  const fn = (x: number) => { seen.push(x); return x % 2 === 0 ? just(x * 10) : nothing(); };
  const got1 = norm(fm([1, 2, 3, 4], fn));
  if (!same(got1, [20, 40])) throw new Error(`maybe.filterMap([1,2,3,4], x => even ? Just(x*10) : Nothing) expected [20,40], got ${show(got1)}`);
  if (!same(seen, [1, 2, 3, 4])) throw new Error(`maybe.filterMap must call fn once per item in order; got calls ${JSON.stringify(seen)}`);
  const curried = fm(fn);
  if (typeof curried !== 'function') throw new Error(`maybe.filterMap(fn) expected to return a function, got ${typeof curried}`);
  const got2 = norm(curried([1, 2, 3, 4]));
  if (!same(got2, [20, 40])) throw new Error(`maybe.filterMap(fn)([1,2,3,4]) expected [20,40], got ${show(got2)}`);
  const none = norm(fm([1, 3], fn));
  const empty = norm(fm([], fn));
  if (!same(none, []) || !same(empty, [])) throw new Error(`maybe.filterMap with no Justs / empty input expected [], got ${show(none)} and ${show(empty)}`);
});

test('maybe.firstJust returns the first Just, else Nothing', () => {
  const fj = need(maybe, 'maybe', 'firstJust');
  const a = fj([nothing(), just(2), just(3)]);
  if (!a || a.isJust !== true || a.value !== 2) throw new Error(`maybe.firstJust([Nothing, Just(2), Just(3)]) expected Just(2), got ${show(a)}`);
  const b = fj([just(1)]);
  if (!b || b.isJust !== true || b.value !== 1) throw new Error(`maybe.firstJust([Just(1)]) expected Just(1), got ${show(b)}`);
  for (const input of [[], [nothing(), nothing()]]) {
    const c = fj(input);
    if (!c || c.isNothing !== true) throw new Error(`maybe.firstJust(${input.length ? '[Nothing, Nothing]' : '[]'}) expected Nothing, got ${show(c)}`);
  }
});

// Whether partition's [oks, errs] hold bare values or Ok/Err wrappers is not stated; accept both.
const normR = (xs: any) => (Array.isArray(xs) ? xs.map((x: any) => (x && typeof x === 'object' && 'isOk' in x ? (x.isOk ? x.value : x.error) : x)) : xs);

test('result.partition splits into [oks, errs], keeping order', () => {
  const partition = need(result, 'result', 'partition');
  const cases: [any[], any[], any[]][] = [
    [[ok(1), err('a'), ok(2), err('b')], [1, 2], ['a', 'b']],
    [[ok(1), ok(2)], [1, 2], []],
    [[err('x'), err('y')], [], ['x', 'y']],
    [[], [], []],
    [[err('x'), ok(5)], [5], ['x']],
  ];
  for (const [input, oks, errs] of cases) {
    const got = partition(input);
    if (!Array.isArray(got) || got.length !== 2) throw new Error(`result.partition(${input.map(show).join(', ')}) expected a 2-element array [oks, errs], got ${show(got)}`);
    if (JSON.stringify(normR(got[0])) !== JSON.stringify(oks) || JSON.stringify(normR(got[1])) !== JSON.stringify(errs))
      throw new Error(`result.partition(${input.map(show).join(', ')}) expected oks ${JSON.stringify(oks)} and errs ${JSON.stringify(errs)}, got oks ${show(normR(got[0]))} and errs ${show(normR(got[1]))}`);
  }
});
