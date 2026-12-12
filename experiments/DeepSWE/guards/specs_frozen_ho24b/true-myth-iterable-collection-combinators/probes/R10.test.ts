import { task, Task, need, isOkWith, show } from './support';

// fn rejects `failures` times (a given number of calls), then resolves 'done'.
function flaky(failures: number) {
  const st = { calls: 0 };
  const fn = () => { st.calls++; return st.calls <= failures ? Task.reject('r' + st.calls) : Task.resolve('done'); };
  return { fn, st };
}

const table: [string, number, number, boolean, number][] = [
  // label, n, failures before success, expect Ok, expected calls
  ['succeeds first time', 2, 0, true, 1],
  ['fails twice then succeeds, n=2', 2, 2, true, 3],
  ['fails once then succeeds, n=1', 1, 1, true, 2],
  ['always fails, n=2', 2, 1000, false, 3],
  ['always fails, n=3', 3, 1000, false, 4],
  ['always fails, n=0', 0, 1000, false, 1],
  ['succeeds first time, n=0', 0, 0, true, 1],
  ['needs exactly n+1 calls with n=3', 3, 3, true, 4],
];
for (const [label, n, failures, wantOk, wantCalls] of table) {
  test(`retryN: ${label}`, async () => {
    const retryN = need(task, 'task', 'retryN');
    const { fn, st } = flaky(failures);
    const r = await retryN(n, fn);
    if (!r || (wantOk ? r.isOk !== true : r.isErr !== true)) throw new Error(`task.retryN(${n}, fn) where fn rejects ${failures > 100 ? 'always' : failures + ' time(s) then resolves'}: expected the task to ${wantOk ? "resolve" : "reject"}, got ${show(r)}`);
    if (wantOk && !isOkWith(r, 'done')) throw new Error(`task.retryN(${n}, fn): expected resolved value 'done', got ${show(r)}`);
    if (st.calls !== wantCalls) throw new Error(`task.retryN(${n}, fn) with ${failures > 100 ? 'an always-rejecting' : failures + ' initial rejection(s)'} fn: expected fn called ${wantCalls} time(s) (1 try + up to ${n} retries), called ${st.calls}`);
  });
}
