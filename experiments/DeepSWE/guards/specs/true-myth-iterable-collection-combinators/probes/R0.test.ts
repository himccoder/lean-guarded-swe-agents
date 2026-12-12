import { maybe, result, task, toolbelt, Maybe, Result, Task, just, ok, isJustWith, isOkWith, show } from './support';

const expectedExports: Record<string, [any, string[]]> = {
  maybe: [maybe, ['sequence', 'traverse', 'zip', 'zipWith', 'compact', 'filterMap', 'firstJust']],
  result: [result, ['sequence', 'traverse', 'zip', 'zipWith', 'partition']],
  task: [task, ['sequence', 'traverse', 'zip', 'zipWith', 'traverseSerial', 'tap', 'tapRejected', 'retryN']],
  toolbelt: [toolbelt, ['sequenceMaybeAsResult', 'traverseMaybeAsResult', 'zipMaybeAsResult']],
};

test('new entry points exist', () => {
  const missing: string[] = [];
  for (const [name, [ns, fns]] of Object.entries(expectedExports)) {
    for (const f of fns) if (typeof ns[f] !== 'function') missing.push(`${name}.${f}`);
  }
  if (typeof Maybe.just(1)[Symbol.iterator] !== 'function') missing.push('Maybe[Symbol.iterator]');
  if (typeof Result.ok(1)[Symbol.iterator] !== 'function') missing.push('Result[Symbol.iterator]');
  if (typeof Task.resolve(1)[Symbol.asyncIterator] !== 'function') missing.push('Task[Symbol.asyncIterator]');
  if (missing.length) throw new Error('missing exports: ' + missing.join(', '));
});

test('simplest examples run', async () => {
  const m = maybe.sequence([just(1), just(2)]);
  if (!isJustWith(m, [1, 2])) throw new Error(`maybe.sequence([Just(1), Just(2)]) expected Just([1,2]), got ${show(m)}`);
  const r = result.sequence([ok(1), ok(2)]);
  if (!isOkWith(r, [1, 2])) throw new Error(`result.sequence([Ok(1), Ok(2)]) expected Ok([1,2]), got ${show(r)}`);
  const t = await task.sequence([Task.resolve(1), Task.resolve(2)]);
  if (!isOkWith(t, [1, 2])) throw new Error(`await task.sequence([resolved 1, resolved 2]) expected Ok([1,2]), got ${show(t)}`);
  const items: any[] = [];
  for await (const x of Task.resolve(7)) items.push(x);
  if (items.length !== 1 || !isOkWith(items[0], 7)) throw new Error(`for await over a resolved task expected exactly [Ok(7)], got ${items.map(show).join(',')}`);
  const tb = toolbelt.sequenceMaybeAsResult('E', [just(1)]);
  if (!isOkWith(tb, [1])) throw new Error(`toolbelt.sequenceMaybeAsResult('E', [Just(1)]) expected Ok([1]), got ${show(tb)}`);
});
