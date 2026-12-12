import { maybe, result, need, just, nothing, ok, err, isJustWith, isOkWith, isErrWith, show } from './support';

test('maybe.zip', () => {
  const zip = need(maybe, 'maybe', 'zip');
  const a = zip(just(1), just('a'));
  if (!isJustWith(a, [1, 'a'])) throw new Error(`maybe.zip(Just(1), Just('a')) expected Just([1,'a']), got ${show(a)}`);
  for (const [x, y, d] of [[nothing(), just(2), 'Nothing, Just(2)'], [just(1), nothing(), 'Just(1), Nothing'], [nothing(), nothing(), 'Nothing, Nothing']] as any[]) {
    const r = zip(x, y);
    if (!r || r.isNothing !== true) throw new Error(`maybe.zip(${d}) expected Nothing, got ${show(r)}`);
  }
});

test('result.zip', () => {
  const zip = need(result, 'result', 'zip');
  const a = zip(ok(1), ok('a'));
  if (!isOkWith(a, [1, 'a'])) throw new Error(`result.zip(Ok(1), Ok('a')) expected Ok([1,'a']), got ${show(a)}`);
  const b = zip(err('e1'), ok(2));
  if (!isErrWith(b, 'e1')) throw new Error(`result.zip(Err('e1'), Ok(2)) expected Err('e1'), got ${show(b)}`);
  const c = zip(ok(1), err('e2'));
  if (!isErrWith(c, 'e2')) throw new Error(`result.zip(Ok(1), Err('e2')) expected Err('e2'), got ${show(c)}`);
});

test('maybe.zipWith: data first, combiner last; combiner gets (a, b)', () => {
  const zw = need(maybe, 'maybe', 'zipWith');
  const calls: any[] = [];
  const r = zw(just(10), just(3), (a: any, b: any) => { calls.push([a, b]); return a - b; });
  if (!r || r.isJust !== true) throw new Error(`maybe.zipWith(Just(10), Just(3), fn) expected a Just, got ${show(r)}`);
  if (JSON.stringify(calls) !== '[[10,3]]') throw new Error(`maybe.zipWith(Just(10), Just(3), fn): expected fn called exactly once with (10, 3), got calls ${JSON.stringify(calls)}`);
  for (const [x, y] of [[nothing(), just(3)], [just(10), nothing()]] as any[]) {
    const n = zw(x, y, () => 1);
    if (!n || n.isNothing !== true) throw new Error(`maybe.zipWith with a Nothing argument expected Nothing, got ${show(n)}`);
  }
});

test('result.zipWith: data first, combiner last; combiner gets (a, b)', () => {
  const zw = need(result, 'result', 'zipWith');
  const calls: any[] = [];
  const r = zw(ok(10), ok(3), (a: any, b: any) => { calls.push([a, b]); return a - b; });
  if (!r || r.isOk !== true) throw new Error(`result.zipWith(Ok(10), Ok(3), fn) expected an Ok, got ${show(r)}`);
  if (JSON.stringify(calls) !== '[[10,3]]') throw new Error(`result.zipWith(Ok(10), Ok(3), fn): expected fn called exactly once with (10, 3), got calls ${JSON.stringify(calls)}`);
  const e1 = zw(err('x'), ok(3), () => 1);
  if (!isErrWith(e1, 'x')) throw new Error(`result.zipWith(Err('x'), Ok(3), fn) expected Err('x'), got ${show(e1)}`);
  const e2 = zw(ok(10), err('y'), () => 1);
  if (!isErrWith(e2, 'y')) throw new Error(`result.zipWith(Ok(10), Err('y'), fn) expected Err('y'), got ${show(e2)}`);
});
