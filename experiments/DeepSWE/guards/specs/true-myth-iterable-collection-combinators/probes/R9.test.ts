import { task, Task, need, isOkWith, isErrWith, show } from './support';

const later = (v: any, ms: number) => new Task((res: any) => setTimeout(() => res(v), ms));
const laterReject = (e: any, ms: number) => new Task((_: any, rej: any) => setTimeout(() => rej(e), ms));

test('tap: side effect on the resolved value, value passes through unchanged', async () => {
  const tap = need(task, 'task', 'tap');
  for (const curried of [false, true]) {
    const label = curried ? 'tap(fn)(task)' : 'tap(task, fn)';
    const seen: any[] = [];
    const fn = (v: any) => { seen.push(v); return 'ignored-return'; };
    const t = curried ? tap(fn)(later({ k: 1 }, 10)) : tap(later({ k: 1 }, 10), fn);
    const r = await t;
    if (!isOkWith(r, { k: 1 })) throw new Error(`task.${label} on a task resolving {k:1} expected Ok({k:1}) unchanged, got ${show(r)}`);
    if (seen.length !== 1 || JSON.stringify(seen[0]) !== '{"k":1}') throw new Error(`task.${label}: expected fn called once with the resolved value, got ${JSON.stringify(seen)}`);
    const seen2: any[] = [];
    const t2 = curried ? tap((v: any) => { seen2.push(v); })(laterReject('nope', 10)) : tap(laterReject('nope', 10), (v: any) => { seen2.push(v); });
    const r2 = await t2;
    if (!isErrWith(r2, 'nope')) throw new Error(`task.${label} on a rejected task ('nope') expected Err('nope') unchanged, got ${show(r2)}`);
    if (seen2.length) throw new Error(`task.${label}: fn must not run for a rejected task, it was called with ${JSON.stringify(seen2)}`);
  }
  const f = tap(() => {});
  if (typeof f !== 'function') throw new Error(`task.tap(fn) expected to return a function, got ${typeof f}`);
});

test('tapRejected: side effect on the rejection reason, rejection passes through unchanged', async () => {
  const tapRejected = need(task, 'task', 'tapRejected');
  for (const curried of [false, true]) {
    const label = curried ? 'tapRejected(fn)(task)' : 'tapRejected(task, fn)';
    const seen: any[] = [];
    const fn = (e: any) => { seen.push(e); return 'ignored-return'; };
    const t = curried ? tapRejected(fn)(laterReject('why', 10)) : tapRejected(laterReject('why', 10), fn);
    const r = await t;
    if (!isErrWith(r, 'why')) throw new Error(`task.${label} on a task rejecting 'why' expected Err('why') unchanged, got ${show(r)}`);
    if (seen.length !== 1 || seen[0] !== 'why') throw new Error(`task.${label}: expected fn called once with 'why', got ${JSON.stringify(seen)}`);
    const seen2: any[] = [];
    const t2 = curried ? tapRejected((e: any) => { seen2.push(e); })(later(5, 10)) : tapRejected(later(5, 10), (e: any) => { seen2.push(e); });
    const r2 = await t2;
    if (!isOkWith(r2, 5)) throw new Error(`task.${label} on a resolved task (5) expected Ok(5) unchanged, got ${show(r2)}`);
    if (seen2.length) throw new Error(`task.${label}: fn must not run for a resolved task, it was called with ${JSON.stringify(seen2)}`);
  }
  const f = tapRejected(() => {});
  if (typeof f !== 'function') throw new Error(`task.tapRejected(fn) expected to return a function, got ${typeof f}`);
});
