import { toolbelt, need, just, nothing, ok, isOkWith, show } from './support';

const same = (r: any, e: any) => !!r && r.isErr === true && r.error === e;
const E = { code: 'missing' };

for (const errValue of ['E', E] as any[]) {
  const ev = typeof errValue === 'string' ? "'E'" : '{code:"missing"}';
  test(`toolbelt.sequenceMaybeAsResult with errValue ${ev}`, () => {
    const f = need(toolbelt, 'toolbelt', 'sequenceMaybeAsResult');
    const a = f(errValue, [just(1), just(2)]);
    if (!isOkWith(a, [1, 2])) throw new Error(`sequenceMaybeAsResult(${ev}, [Just(1), Just(2)]) expected Ok([1,2]), got ${show(a)}`);
    const b = f(errValue, [just(1), nothing(), just(3)]);
    if (!same(b, errValue)) throw new Error(`sequenceMaybeAsResult(${ev}, [Just(1), Nothing, Just(3)]) expected Err(${ev}), got ${show(b)}`);
    const c = f(errValue, []);
    if (!isOkWith(c, [])) throw new Error(`sequenceMaybeAsResult(${ev}, []) expected Ok([]), got ${show(c)}`);
    const cur = f(errValue);
    if (typeof cur !== 'function') throw new Error(`sequenceMaybeAsResult(${ev}) expected to return a function, got ${typeof cur}`);
    const d = cur([just(1), just(2)]);
    const e = cur([nothing()]);
    if (!isOkWith(d, [1, 2]) || !same(e, errValue)) throw new Error(`sequenceMaybeAsResult(${ev})(maybes) expected Ok([1,2]) and Err(${ev}), got ${show(d)} and ${show(e)}`);
  });

  test(`toolbelt.traverseMaybeAsResult with errValue ${ev}`, () => {
    const f = need(toolbelt, 'toolbelt', 'traverseMaybeAsResult');
    const fn = (x: number) => (x > 0 ? just(x * 2) : nothing());
    const a = f(errValue, [1, 2], fn);
    if (!isOkWith(a, [2, 4])) throw new Error(`traverseMaybeAsResult(${ev}, [1,2], fn) expected Ok([2,4]), got ${show(a)}`);
    const b = f(errValue, [1, 0, 2], fn);
    if (!same(b, errValue)) throw new Error(`traverseMaybeAsResult(${ev}, [1,0,2], fn returning Nothing for 0) expected Err(${ev}), got ${show(b)}`);
    const c = f(errValue, [], fn);
    if (!isOkWith(c, [])) throw new Error(`traverseMaybeAsResult(${ev}, [], fn) expected Ok([]), got ${show(c)}`);
    const cur = f(errValue);
    if (typeof cur !== 'function') throw new Error(`traverseMaybeAsResult(${ev}) expected to return a function taking (items, fn), got ${typeof cur}`);
    const d = cur([1, 2], fn);
    const e = cur([1, 0], fn);
    if (!isOkWith(d, [2, 4]) || !same(e, errValue)) throw new Error(`traverseMaybeAsResult(${ev})(items, fn) expected Ok([2,4]) and Err(${ev}), got ${show(d)} and ${show(e)}`);
  });

  test(`toolbelt.zipMaybeAsResult with errValue ${ev}`, () => {
    const f = need(toolbelt, 'toolbelt', 'zipMaybeAsResult');
    const a = f(errValue, just(1), just('a'));
    if (!isOkWith(a, [1, 'a'])) throw new Error(`zipMaybeAsResult(${ev}, Just(1), Just('a')) expected Ok([1,'a']), got ${show(a)}`);
    const b = f(errValue, nothing(), just('a'));
    const c = f(errValue, just(1), nothing());
    const d = f(errValue, nothing(), nothing());
    if (!same(b, errValue) || !same(c, errValue) || !same(d, errValue)) throw new Error(`zipMaybeAsResult(${ev}, ...) with a Nothing expected Err(${ev}) in each of (Nothing,Just), (Just,Nothing), (Nothing,Nothing); got ${show(b)}, ${show(c)}, ${show(d)}`);
    const cur = f(errValue);
    if (typeof cur !== 'function') throw new Error(`zipMaybeAsResult(${ev}) expected to return a function taking (a, b), got ${typeof cur}`);
    const g = cur(just(1), just('a'));
    const h = cur(just(1), nothing());
    if (!isOkWith(g, [1, 'a']) || !same(h, errValue)) throw new Error(`zipMaybeAsResult(${ev})(a, b) expected Ok([1,'a']) and Err(${ev}), got ${show(g)} and ${show(h)}`);
  });
}
