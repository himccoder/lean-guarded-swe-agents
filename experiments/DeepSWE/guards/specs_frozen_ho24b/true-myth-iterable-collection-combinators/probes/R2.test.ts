import { Task, result, isOkWith, isErrWith, show, noinfo } from './support';

async function collect(t: any): Promise<any[]> {
  if (typeof t[Symbol.asyncIterator] !== 'function') throw new Error('Task[Symbol.asyncIterator] is not a function');
  const out: any[] = [];
  for await (const x of t) {
    out.push(x);
    if (out.length > 5) break;
  }
  return out;
}

test('already resolved task yields exactly one Ok', async () => {
  const got = await collect(Task.resolve(5));
  if (got.length !== 1 || !isOkWith(got[0], 5)) throw new Error(`for await over Task.resolve(5): expected exactly [Ok(5)], got [${got.map(show)}]`);
});

test('already rejected task yields exactly one Err', async () => {
  const got = await collect(Task.reject('boom'));
  if (got.length !== 1 || !isErrWith(got[0], 'boom')) throw new Error(`for await over Task.reject('boom'): expected exactly [Err('boom')], got [${got.map(show)}]`);
});

test('pending task that later resolves yields exactly one Ok', async () => {
  const t = new Task((resolve: any) => setTimeout(() => resolve({ a: 1 }), 20));
  const got = await collect(t);
  if (got.length !== 1 || !isOkWith(got[0], { a: 1 })) throw new Error(`for await over a pending-then-resolved task: expected exactly [Ok({a:1})], got [${got.map(show)}]`);
});

test('pending task that later rejects yields exactly one Err', async () => {
  const t = new Task((_: any, reject: any) => setTimeout(() => reject('late'), 20));
  const got = await collect(t);
  if (got.length !== 1 || !isErrWith(got[0], 'late')) throw new Error(`for await over a pending-then-rejected task: expected exactly [Err('late')], got [${got.map(show)}]`);
});

test('yielded items are Results; iterator is then done', async () => {
  const it = Task.resolve(1)[Symbol.asyncIterator]();
  const first = await it.next();
  if (first.done || !result.isInstance(first.value)) throw new Error(`first next() expected a Result value, got ${JSON.stringify(first)}`);
  const second = await it.next();
  if (!second.done) throw new Error(`second next() expected done: true, got ${show(second.value)}`);
});
