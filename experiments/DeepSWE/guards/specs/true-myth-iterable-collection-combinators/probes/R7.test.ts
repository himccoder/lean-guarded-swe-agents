import { task, Task, need, isOkWith, isErrWith, show } from './support';

function setup(failAt: number | null) {
  const log: string[] = [];
  const fn = (i: number) => {
    log.push('start' + i);
    // earlier items take longer, so a concurrent implementation would finish them out of order
    return new Task((res: any, rej: any) => setTimeout(() => { log.push('end' + i); i === failAt ? rej('fail' + i) : res(i * 10); }, 40 - i * 10));
  };
  return { log, fn };
}

test('traverseSerial runs one item at a time, in order', async () => {
  const ts = need(task, 'task', 'traverseSerial');
  for (const curried of [false, true]) {
    const { log, fn } = setup(null);
    const r = await (curried ? ts(fn)([0, 1, 2]) : ts([0, 1, 2], fn));
    if (!isOkWith(r, [0, 10, 20])) throw new Error(`task.traverseSerial${curried ? '(fn)(items)' : '(items, fn)'} expected Ok([0,10,20]), got ${show(r)}`);
    const want = 'start0,end0,start1,end1,start2,end2';
    if (log.join(',') !== want) throw new Error(`traverseSerial must start item i+1 only after item i resolved; expected event order ${want}, got ${log.join(',')}`);
  }
});

test('traverseSerial stops at the first rejection and does not start later items', async () => {
  const ts = need(task, 'task', 'traverseSerial');
  for (const [failAt, wantLog] of [[0, 'start0,end0'], [1, 'start0,end0,start1,end1']] as [number, string][]) {
    for (const curried of [false, true]) {
      const { log, fn } = setup(failAt);
      const r = await (curried ? ts(fn)([0, 1, 2, 3]) : ts([0, 1, 2, 3], fn));
      if (!isErrWith(r, 'fail' + failAt)) throw new Error(`task.traverseSerial with item ${failAt} rejecting expected Err('fail${failAt}'), got ${show(r)}`);
      await new Promise((r) => setTimeout(r, 120));
      if (log.join(',') !== wantLog) throw new Error(`traverseSerial must stop at the first rejection; with item ${failAt} rejecting expected events ${wantLog}, got ${log.join(',')}`);
    }
  }
});

test('traverseSerial of an empty array resolves to an empty array', async () => {
  const ts = need(task, 'task', 'traverseSerial');
  const r = await ts([], () => Task.resolve(1));
  if (!isOkWith(r, [])) throw new Error(`task.traverseSerial([], fn) expected Ok([]), got ${show(r)}`);
});
