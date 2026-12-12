import { task, Task, need, isOkWith, isErrWith, show } from './support';

const later = (v: any, ms: number) => new Task((res: any) => setTimeout(() => res(v), ms));
const laterReject = (e: any, ms: number) => new Task((_: any, rej: any) => setTimeout(() => rej(e), ms));

test('task.sequence: values in input order (even when resolution order differs), empty, rejection', async () => {
  const seq = need(task, 'task', 'sequence');
  const a = await seq([later(1, 40), later(2, 5), later(3, 20)]);
  if (!isOkWith(a, [1, 2, 3])) throw new Error(`task.sequence([1 after 40ms, 2 after 5ms, 3 after 20ms]) expected Ok([1,2,3]) in input order, got ${show(a)}`);
  const e = await seq([]);
  if (!isOkWith(e, [])) throw new Error(`task.sequence([]) expected Ok([]), got ${show(e)}`);
  const r = await seq([later(1, 5), laterReject('boom', 10), later(3, 5)]);
  if (!isErrWith(r, 'boom')) throw new Error(`task.sequence with one rejecting task ('boom') expected Err('boom'), got ${show(r)}`);
});

test('task.traverse(items, fn) and traverse(fn)(items)', async () => {
  const trav = need(task, 'task', 'traverse');
  const fn = (x: number) => (x === 99 ? laterReject('bad' + x, 5) : later(x * 10, 30 - x * 5));
  const a = await trav([1, 2, 3], fn);
  if (!isOkWith(a, [10, 20, 30])) throw new Error(`task.traverse([1,2,3], x => resolves x*10) expected Ok([10,20,30]) in input order, got ${show(a)}`);
  const curried = trav(fn);
  if (typeof curried !== 'function') throw new Error(`task.traverse(fn) expected to return a function, got ${typeof curried}`);
  const b = await curried([1, 2, 3]);
  if (!isOkWith(b, [10, 20, 30])) throw new Error(`task.traverse(fn)([1,2,3]) expected Ok([10,20,30]), got ${show(b)}`);
  const c = await trav([1, 99, 3], fn);
  const d = await trav(fn)([1, 99, 3]);
  for (const x of [c, d]) if (!isErrWith(x, 'bad99')) throw new Error(`task.traverse with fn rejecting for 99 expected Err('bad99'), got ${show(x)}`);
  const e = await trav([], fn);
  if (!isOkWith(e, [])) throw new Error(`task.traverse([], fn) expected Ok([]), got ${show(e)}`);
});

test('task.zip', async () => {
  const zip = need(task, 'task', 'zip');
  const a = await zip(later(1, 20), later('a', 5));
  if (!isOkWith(a, [1, 'a'])) throw new Error(`task.zip(resolves 1, resolves 'a') expected Ok([1,'a']), got ${show(a)}`);
  const b = await zip(Task.reject('x'), later('a', 5));
  if (!isErrWith(b, 'x')) throw new Error(`task.zip(rejected 'x', resolved) expected Err('x'), got ${show(b)}`);
  const c = await zip(later(1, 5), Task.reject('y'));
  if (!isErrWith(c, 'y')) throw new Error(`task.zip(resolved, rejected 'y') expected Err('y'), got ${show(c)}`);
});

test('task.zipWith: data first, combiner last, combiner gets (a, b)', async () => {
  const zw = need(task, 'task', 'zipWith');
  const calls: any[] = [];
  const a = await zw(later(10, 20), later(3, 5), (x: any, y: any) => { calls.push([x, y]); return x - y; });
  if (!a || a.isOk !== true) throw new Error(`task.zipWith(resolves 10, resolves 3, fn) expected Ok, got ${show(a)}`);
  if (JSON.stringify(calls) !== '[[10,3]]') throw new Error(`task.zipWith(resolves 10, resolves 3, fn): expected fn called once with (10, 3), got ${JSON.stringify(calls)}`);
  const calls2: any[] = [];
  const b = await zw(Task.reject('x'), later(3, 5), (...args: any[]) => { calls2.push(args); return 1; });
  if (!isErrWith(b, 'x')) throw new Error(`task.zipWith(rejected 'x', resolved, fn) expected Err('x'), got ${show(b)}`);
  const c = await zw(later(3, 5), Task.reject('y'), (...args: any[]) => { calls2.push(args); return 1; });
  if (!isErrWith(c, 'y')) throw new Error(`task.zipWith(resolved, rejected 'y', fn) expected Err('y'), got ${show(c)}`);
  if (calls2.length) throw new Error(`task.zipWith must not call the combiner when an input rejects; it was called ${calls2.length} time(s)`);
});
