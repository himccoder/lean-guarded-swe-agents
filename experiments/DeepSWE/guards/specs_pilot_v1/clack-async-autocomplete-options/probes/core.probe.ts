// Guard probes for AutocompletePrompt (packages/core). Each test is named "<ID>: ..."; probes/lib.sh runs
// this file (copied in-repo as packages/core/test/zz_guard_*.test.ts) and reports per requirement ID.
// Only public API is used: the AutocompletePrompt export, its constructor options, and the public members the
// task text names (filteredOptions, loading, loadError, searchTooShort, retryCount, clearCache()).
import { Readable, Writable } from 'node:stream';
import { afterEach, test, vi } from 'vitest';
import { AutocompletePrompt } from '../src/index.js';

class MockReadable extends Readable {
	protected _buffer: unknown[] | null = [];
	_read() {
		if (this._buffer === null) {
			this.push(null);
			return;
		}
		for (const val of this._buffer) this.push(val);
		this._buffer = [];
	}
}

class MockWritable extends Writable {
	public buffer: string[] = [];
	public isTTY = false;
	public columns = 80;
	public rows = 20;
	_write(chunk: any, _enc: BufferEncoding, cb: (error?: Error | null) => void): void {
		this.buffer.push(chunk.toString());
		cb();
	}
}

const FRUITS = [
	{ value: 'apple', label: 'Apple' },
	{ value: 'banana', label: 'Banana' },
	{ value: 'cherry', label: 'Cherry' },
	{ value: 'grape', label: 'Grape' },
	{ value: 'orange', label: 'Orange' },
];

afterEach(() => {
	vi.clearAllTimers();
	vi.useRealTimers();
});

// ---------------------------------------------------------------- helpers
function fail(msg: string): never {
	throw new Error(msg);
}
function check(cond: unknown, msg: string) {
	if (!cond) fail(msg);
}
const J = (x: unknown) => {
	try {
		return JSON.stringify(x);
	} catch {
		return String(x);
	}
};
const opts = (s: string, n = 2) =>
	Array.from({ length: n }, (_, i) => ({ value: `opt-${s}-${i}`, label: `opt-${s}-${i}` }));
const vals = (p: any) => (Array.isArray(p.filteredOptions) ? p.filteredOptions.map((o: any) => o?.value) : p.filteredOptions);
const sameVals = (p: any, s: string, n = 2) => J(vals(p)) === J(opts(s, n).map((o) => o.value));
const tick = (ms: number) => vi.advanceTimersByTimeAsync(ms);
async function tickTo(t: number) {
	const d = t - Date.now();
	if (d > 0) await tick(d);
}

function typeKeys(input: Readable, s: string) {
	for (const ch of s) input.emit('keypress', ch, { name: ch, sequence: ch });
}
function backspace(input: Readable) {
	input.emit('keypress', '', { name: 'backspace' });
}
function submit(input: Readable) {
	input.emit('keypress', '', { name: 'return' });
}
function ctrlC(input: Readable) {
	input.emit('keypress', '\x03', { name: 'c', ctrl: true });
}

type Call = {
	search: any;
	arg2: any;
	signal: any;
	t: number;
	settled: boolean;
	resolve: (v: any) => void;
	reject: (e: any) => void;
};

// Resolver whose promises are settled by the test (deferred), or immediately via `auto`.
function fetcher(auto?: (search: any, nth: number) => any) {
	const calls: Call[] = [];
	const fn = function (this: any, search: any, arg2: any) {
		let resolve!: (v: any) => void;
		let reject!: (e: any) => void;
		const promise = new Promise((res, rej) => {
			resolve = res;
			reject = rej;
		});
		const c: Call = { search, arg2, signal: arg2?.signal, t: Date.now(), settled: false, resolve, reject };
		c.resolve = (v) => {
			c.settled = true;
			resolve(v);
		};
		c.reject = (e) => {
			c.settled = true;
			reject(e);
		};
		calls.push(c);
		if (auto) {
			const r = auto(search, calls.length);
			if (r === PENDING) return promise;
			if (r instanceof Error || (r && r.__reject)) c.reject(r.__reject ?? r);
			else c.resolve(r);
		}
		return promise;
	};
	const of = (s: string) => calls.filter((c) => c.search === s);
	return { fn, calls, of };
}
const PENDING = Symbol('pending');

function make(extra: Record<string, unknown>) {
	const input = new MockReadable();
	const output = new MockWritable();
	const renders = { n: 0 };
	let p: any;
	try {
		p = new (AutocompletePrompt as any)({
			input,
			output,
			render(this: any) {
				renders.n++;
				const v = Array.isArray(this.filteredOptions) ? this.filteredOptions.map((o: any) => o?.value).join(',') : '?';
				return `F[${v}] L=${String(this.loading)}`;
			},
			...extra,
		});
	} catch (e: any) {
		fail(`new AutocompletePrompt({options: <${typeof extra.options === 'function' ? 'function' : 'array'}>, ...}) threw: ${e?.name}: ${e?.message}`);
	}
	return { p, input, output, renders };
}

// start: construct + prompt() + settle the initial (detection) fetch with opts('') when deferred
async function startAsync(extra: Record<string, unknown>, f: ReturnType<typeof fetcher>, settleInitial = true) {
	const m = make({ options: f.fn, ...extra });
	const done = m.p.prompt();
	await tick(0);
	if (settleInitial) {
		for (const c of f.calls) if (!c.settled) c.resolve(opts(String(c.search ?? '')));
		await tick(2000);
	}
	return { ...m, done };
}

// type `s` and let any debounce (default 100-300ms, or debounceMs set by the test) elapse
async function typeAndWait(input: Readable, s: string, ms = 1000) {
	typeKeys(input, s);
	await tick(ms);
}

function trackUnhandled() {
	const seen: unknown[] = [];
	const h = (e: unknown) => seen.push(e);
	process.on('unhandledRejection', h);
	return {
		seen,
		stop() {
			process.off('unhandledRejection', h);
		},
	};
}

const abortErr = () => Object.assign(new Error('The operation was aborted'), { name: 'AbortError' });

// ================================================================ existing forms (preserve)
test('R1: static array options keep synchronous filtering and submit behaviour', async () => {
	const { p, input } = make({ options: FRUITS });
	const done = p.prompt();
	check(J(vals(p)) === J(FRUITS.map((f) => f.value)), `static options: expected filteredOptions = all 5 fruits after prompt(), got ${J(vals(p))}`);
	check(J((p.options ?? []).map((o: any) => o.value)) === J(FRUITS.map((f) => f.value)), `static options: expected prompt.options to return the array, got ${J(p.options)}`);
	typeKeys(input, 'ap');
	check(J(vals(p)) === J(['apple', 'grape']), `static options: after typing 'ap' expected filteredOptions [apple,grape] immediately (no timers), got ${J(vals(p))}`);
	submit(input);
	const v = await done;
	check(v === 'apple', `static options: expected submit to resolve 'apple', got ${J(v)}`);
});

test('R2: synchronous options function is still called with this=prompt and re-evaluated on every input change', async () => {
	let badThis = false;
	const fn = function (this: any) {
		if (!this || typeof this.userInput !== 'string') badThis = true;
		const u = this?.userInput ?? '';
		return u.length >= 2
			? [{ value: 'two-ab' }, { value: 'two-zz' }, { value: 'two-abc' }]
			: [{ value: 'one-a' }, { value: 'one-b' }];
	};
	const { p, input } = make({ options: fn });
	const done = p.prompt();
	check(J(vals(p)) === J(['one-a', 'one-b']), `sync options fn: expected filteredOptions [one-a,one-b] after prompt(), got ${J(vals(p))}`);
	typeKeys(input, 'a');
	check(J(vals(p)) === J(['one-a']), `sync options fn: after typing 'a' expected [one-a] immediately, got ${J(vals(p))}`);
	typeKeys(input, 'b');
	check(J(vals(p)) === J(['two-ab', 'two-abc']), `sync options fn (depends on this.userInput): after typing 'ab' expected [two-ab,two-abc] immediately (function re-evaluated, then filtered), got ${J(vals(p))}`);
	check(J((p.options ?? []).map((o: any) => o.value)) === J(['two-ab', 'two-zz', 'two-abc']), `sync options fn: expected prompt.options to return the function's current result, got ${J(p.options)}`);
	check(!badThis, 'sync options fn: was called without `this` bound to the prompt instance');
	submit(input);
	const v = await done;
	check(v === 'two-ab', `sync options fn: expected submit to resolve 'two-ab', got ${J(v)}`);
});

// ================================================================ async detection
test('R3: async options function results are applied to filteredOptions', async () => {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const { p, input } = await startAsync({}, f);
	check(f.calls.length >= 1, 'async options: the options function was never called after prompt()');
	const first = f.calls[0];
	check(sameVals(p, String(first.search)), `async options: expected filteredOptions = resolved result ${J(opts(String(first.search)).map((o) => o.value))} of the initial fetch, got ${J(vals(p))}`);
	await typeAndWait(input, 'ab');
	check(f.of('ab').length >= 1, `async options: after typing 'ab' and waiting 1000ms no fetch with search 'ab' happened (calls: ${J(f.calls.map((c) => c.search))})`);
	check(sameVals(p, 'ab'), `async options: after typing 'ab' expected filteredOptions = fetched [opt-ab-0,opt-ab-1], got ${J(vals(p))}`);
});

test('R4: zero-parameter async function is detected as async', async () => {
	vi.useFakeTimers();
	const m = make({ options: async () => [{ value: 'z1' }, { value: 'z2' }] });
	m.p.prompt();
	await tick(2000);
	check(J(vals(m.p)) === J(['z1', 'z2']), `options: async () => [z1,z2] (no declared params): expected filteredOptions [z1,z2], got ${J(vals(m.p))}`);
});

test('R5: plain function returning a non-Promise thenable is detected as async', async () => {
	vi.useFakeTimers();
	const fn = function () {
		return {
			then(onOk: any, onErr: any) {
				return Promise.resolve([{ value: 't1' }, { value: 't2' }]).then(onOk, onErr);
			},
		};
	};
	const m = make({ options: fn });
	m.p.prompt();
	await tick(2000);
	check(J(vals(m.p)) === J(['t1', 't2']), `options: function () { return {then(){...}} } (a thenable, not a Promise): expected it treated as async and filteredOptions [t1,t2], got ${J(vals(m.p))}`);
});

test('R6: the detection call is the first fetch and its result is used', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const m = make({ options: f.fn });
	m.p.prompt();
	await tick(0);
	check(f.calls.length === 1, `expected exactly 1 call of the async options function after construction+prompt(), got ${f.calls.length}`);
	f.calls[0].resolve(opts('first'));
	await tick(2000);
	check(f.calls.length === 1, `expected the detection call to serve as the first fetch (1 call total with no typing), got ${f.calls.length} calls: ${J(f.calls.map((c) => c.search))}`);
	check(sameVals(m.p, 'first'), `expected filteredOptions = result of the detection call [opt-first-0,opt-first-1], got ${J(vals(m.p))}`);
});

test('R7: resolver receives (search, { signal: AbortSignal })', async () => {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const { input } = await startAsync({}, f);
	const c0 = f.calls[0];
	check(c0 && typeof c0.search === 'string', `initial call: expected 1st argument to be the search string, got ${J(c0?.search)}`);
	check(c0 && c0.arg2 && c0.signal instanceof AbortSignal, `initial call: expected 2nd argument {signal: AbortSignal}, got ${c0 ? String(c0.arg2) : 'no call'}`);
	await typeAndWait(input, 'ab');
	const c = f.of('ab')[0];
	check(c, `after typing 'ab' expected a call with search 'ab'; calls: ${J(f.calls.map((x) => x.search))}`);
	check(c.signal instanceof AbortSignal, `call for 'ab': expected 2nd argument {signal: AbortSignal}, got ${String(c.arg2)}`);
});

// ================================================================ loading / rendering
test('R8: loading is true while a fetch is in flight', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const { p, input } = await startAsync({}, f, false);
	check(f.calls.length >= 1, 'no call of the async options function after prompt()');
	check(p.loading === true, `initial fetch in flight: expected loading === true, got ${J(p.loading)}`);
	f.calls[0].resolve(opts(''));
	await tick(2000);
	typeKeys(input, 'a');
	await tick(1000);
	const c = f.of('a')[0];
	check(c && !c.settled, `after typing 'a' expected a pending fetch for 'a'; calls: ${J(f.calls.map((x) => x.search))}`);
	check(p.loading === true, `fetch for 'a' in flight: expected loading === true, got ${J(p.loading)}`);
});

test('R9: loading is false once the latest fetch has settled (success or failure)', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const { p, input } = await startAsync({}, f, false);
	check(f.calls.length >= 1, 'no call of the async options function after prompt()');
	f.calls[0].resolve(opts(''));
	await tick(2000);
	check(p.loading === false, `after the initial fetch resolved expected loading === false, got ${J(p.loading)}`);
	typeKeys(input, 'x');
	await tick(1000);
	const c = f.of('x')[0];
	check(c, `after typing 'x' expected a fetch for 'x'; calls: ${J(f.calls.map((x) => x.search))}`);
	c.reject(new Error('boom'));
	await tick(2000);
	check(p.loading === false, `after the fetch for 'x' rejected (no retries configured) expected loading === false, got ${J(p.loading)}`);
});

test('R10: no render during construction, even when the first fetch resolves before prompt()', async () => {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const { p, output, renders } = make({ options: f.fn });
	await tick(2000);
	check(output.buffer.length === 0, `constructed but prompt() never called: expected nothing written to output, got ${J(output.buffer.join('').slice(0, 120))}`);
	check(renders.n === 0, `constructed but prompt() never called: expected render() not to be invoked, invoked ${renders.n} time(s)`);
	check(p.state === 'initial', `constructed but prompt() never called: expected state 'initial', got ${J(p.state)}`);
});

test('R11: an active prompt re-renders when async results arrive', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const { output, renders } = await startAsync({}, f, false);
	check(f.calls.length >= 1, 'no call of the async options function after prompt()');
	const mark = output.buffer.length;
	const r0 = renders.n;
	f.calls[0].resolve(opts('ui'));
	await tick(2000);
	const after = output.buffer.slice(mark).join('');
	check(renders.n > r0 && after.includes('opt-ui-0'), `after the fetch resolved with [opt-ui-0,opt-ui-1] expected a re-render showing them; render calls ${r0}->${renders.n}, new output ${J(after.slice(0, 120))}`);
});

// ================================================================ staleness / abort
test('R12: only the latest fetch result is applied (stale results ignored)', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const { p, input } = await startAsync({}, f);
	await typeAndWait(input, 'a');
	await typeAndWait(input, 'b');
	const A = f.of('a')[0];
	const B = f.of('ab')[0];
	check(A && B, `expected pending fetches for 'a' and 'ab'; calls: ${J(f.calls.map((x) => x.search))}`);
	B.resolve(opts('ab'));
	await tick(2000);
	check(sameVals(p, 'ab'), `latest fetch 'ab' resolved: expected filteredOptions [opt-ab-0,opt-ab-1], got ${J(vals(p))}`);
	A.resolve(opts('a'));
	await tick(2000);
	check(sameVals(p, 'ab'), `stale fetch 'a' resolved after 'ab': expected filteredOptions to stay [opt-ab-*], got ${J(vals(p))}`);
	await typeAndWait(input, 'c');
	await typeAndWait(input, 'd');
	const C = f.of('abc')[0];
	const D = f.of('abcd')[0];
	check(C && D, `expected pending fetches for 'abc' and 'abcd'; calls: ${J(f.calls.map((x) => x.search))}`);
	C.resolve(opts('abc'));
	await tick(2000);
	check(!J(vals(p)).includes('opt-abc-'), `stale fetch 'abc' resolved before latest 'abcd': expected its result not applied, filteredOptions = ${J(vals(p))}`);
	D.resolve(opts('abcd'));
	await tick(2000);
	check(sameVals(p, 'abcd'), `latest fetch 'abcd' resolved: expected filteredOptions [opt-abcd-*], got ${J(vals(p))}`);
});

test('R13: starting a new fetch aborts the previous signal', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const { input } = await startAsync({}, f);
	await typeAndWait(input, 'a');
	const A = f.of('a')[0];
	check(A, `expected a fetch for 'a'; calls: ${J(f.calls.map((x) => x.search))}`);
	check(A.signal instanceof AbortSignal, `fetch for 'a' got no AbortSignal (2nd arg ${String(A.arg2)})`);
	check(!A.signal.aborted, "fetch for 'a' signal was already aborted before any newer fetch started");
	await typeAndWait(input, 'b');
	check(f.of('ab').length >= 1, `expected a fetch for 'ab'; calls: ${J(f.calls.map((x) => x.search))}`);
	check(A.signal.aborted === true, "fetch for 'ab' started while 'a' was in flight: expected the 'a' signal to be aborted, it was not");
});

test('R14: a non-SWR cache hit aborts and discards the in-flight fetch', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const { p, input } = await startAsync({ cacheResults: true }, f);
	await typeAndWait(input, 'a');
	check(f.of('a').length === 1, `expected one fetch for 'a'; calls: ${J(f.calls.map((x) => x.search))}`);
	f.of('a')[0].resolve(opts('a'));
	await tick(2000);
	await typeAndWait(input, 'b');
	const AB = f.of('ab')[0];
	check(AB && !AB.settled, `expected a pending fetch for 'ab'; calls: ${J(f.calls.map((x) => x.search))}`);
	backspace(input);
	await tick(1000);
	check(f.of('a').length === 1, `cacheResults: back to cached 'a' expected no refetch, got ${f.of('a').length} fetches for 'a'`);
	check(AB.signal instanceof AbortSignal && AB.signal.aborted, "cache hit for 'a' while 'ab' in flight: expected the 'ab' signal to be aborted, it was not");
	check(sameVals(p, 'a'), `cache hit for 'a': expected filteredOptions = cached [opt-a-*], got ${J(vals(p))}`);
	AB.resolve(opts('ab'));
	await tick(2000);
	check(sameVals(p, 'a'), `invalidated fetch 'ab' resolved later: expected its result discarded (filteredOptions stays [opt-a-*]), got ${J(vals(p))}`);
});

test('R15: entering searchTooShort aborts and discards the in-flight fetch', async () => {
	vi.useFakeTimers();
	const f = fetcher();
	const { p, input } = await startAsync({ minSearchLength: 3 }, f);
	await typeAndWait(input, 'abc');
	const C = f.of('abc')[0];
	check(C && !C.settled, `minSearchLength 3: expected a pending fetch for 'abc'; calls: ${J(f.calls.map((x) => x.search))}`);
	backspace(input);
	await tick(1000);
	check(C.signal instanceof AbortSignal && C.signal.aborted, "input shortened to 'ab' (too short) while 'abc' in flight: expected the 'abc' signal to be aborted, it was not");
	C.resolve(opts('abc'));
	await tick(2000);
	check(Array.isArray(p.filteredOptions) && p.filteredOptions.length === 0, `invalidated fetch 'abc' resolved while input is too short: expected filteredOptions [] (result discarded), got ${J(vals(p))}`);
});

// ================================================================ errors
test('R16: AbortError rejections are ignored silently (loading false, loadError not set)', async () => {
	vi.useFakeTimers();
	const u = trackUnhandled();
	try {
		const f = fetcher((s) => (s === 'x' ? { __reject: abortErr() } : opts(String(s))));
		const { p, input } = await startAsync({}, f);
		await typeAndWait(input, 'x');
		await tick(2000);
		check(f.of('x').length >= 1, `expected a fetch for 'x'; calls: ${J(f.calls.map((x) => x.search))}`);
		check(p.loading === false, `fetch rejected with an error named 'AbortError': expected loading === false, got ${J(p.loading)}`);
		check(!p.loadError, `fetch rejected with an error named 'AbortError': expected loadError not set, got ${J(p.loadError)}`);
		check(u.seen.length === 0, `AbortError was not handled silently: unhandled rejection ${String(u.seen[0])}`);
	} finally {
		u.stop();
	}
});

test('R17: non-abort failures set loadError to a string', async () => {
	vi.useFakeTimers();
	const u = trackUnhandled();
	try {
		const f = fetcher((s) =>
			s === 'x' ? { __reject: new Error('boom') } : s === 'xy' ? { __reject: 'plain string failure' } : opts(String(s))
		);
		const { p, input } = await startAsync({}, f);
		await typeAndWait(input, 'x');
		await tick(2000);
		check(f.of('x').length >= 1, `expected a fetch for 'x'; calls: ${J(f.calls.map((x) => x.search))}`);
		check(typeof p.loadError === 'string', `fetch rejected with Error('boom'): expected loadError to be a string, got ${J(p.loadError)} (${typeof p.loadError})`);
		await typeAndWait(input, 'y');
		await tick(2000);
		check(f.of('xy').length >= 1, `expected a fetch for 'xy'; calls: ${J(f.calls.map((x) => x.search))}`);
		check(typeof p.loadError === 'string', `fetch rejected with a non-Error value ('plain string failure'): expected loadError to be a string, got ${J(p.loadError)} (${typeof p.loadError})`);
		check(u.seen.length === 0, `fetch failure was not handled: unhandled rejection ${String(u.seen[0])}`);
	} finally {
		u.stop();
	}
});

// ================================================================ debounce
test('R18: fetches are debounced by debounceMs', async () => {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const { input } = await startAsync({ debounceMs: 500 }, f);
	const n0 = f.calls.length;
	typeKeys(input, 'a');
	await tick(300);
	typeKeys(input, 'b');
	await tick(400);
	const early = f.calls.slice(n0).map((c) => c.search);
	check(early.length === 0, `debounceMs 500: typed 'a', then 'b' 300ms later; expected no fetch until 500ms after the last key, but at +400ms fetches happened for ${J(early)}`);
	await tick(150);
	const late = f.calls.slice(n0).map((c) => c.search);
	check(late.length === 1 && late[0] === 'ab', `debounceMs 500: expected exactly one fetch (search 'ab') by 550ms after the last key, got ${J(late)}`);
});

test('R19: default debounce is between 100 and 300 ms', async () => {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const { input } = await startAsync({}, f);
	typeKeys(input, 'q');
	await tick(99);
	check(f.of('q').length === 0, 'debounceMs omitted: a fetch for q happened within 99ms of the keystroke (default must be >= 100ms)');
	await tick(202);
	check(f.of('q').length === 1, `debounceMs omitted: expected one fetch for 'q' within 300ms of the keystroke (default must be <= 300ms), got ${f.of('q').length}`);
});

// ================================================================ cache
async function revisitA(extra: Record<string, unknown>, beforeBack?: (p: any) => void) {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const m = await startAsync(extra, f);
	await typeAndWait(m.input, 'a');
	await typeAndWait(m.input, 'b');
	check(f.of('a').length === 1 && f.of('ab').length === 1, `expected one fetch each for 'a' and 'ab'; calls: ${J(f.calls.map((x) => x.search))}`);
	beforeBack?.(m.p);
	backspace(m.input);
	await tick(1000);
	return { ...m, f };
}

test('R20: cacheResults avoids refetching a cached search', async () => {
	const { p, f } = await revisitA({ cacheResults: true });
	check(f.of('a').length === 1, `cacheResults: typed 'a','ab', back to 'a': expected no second fetch for 'a', got ${f.of('a').length} fetches`);
	check(sameVals(p, 'a'), `cacheResults: back to 'a' expected cached filteredOptions [opt-a-*], got ${J(vals(p))}`);
});

test('R21: without cacheResults a revisited search is fetched again', async () => {
	const { f } = await revisitA({});
	check(f.of('a').length === 2, `cacheResults omitted: typed 'a','ab', back to 'a': expected a second fetch for 'a' (caching is opt-in), got ${f.of('a').length}`);
});

test('R22: maxCacheSize bounds the cache', async () => {
	const { f } = await revisitA({ cacheResults: true, maxCacheSize: 1 });
	check(f.of('a').length === 2, `cacheResults + maxCacheSize 1: after caching 'a' then 'ab', back to 'a' expected a refetch ('a' evicted), got ${f.of('a').length} fetches for 'a'`);
});

test('R23: clearCache() empties the cache', async () => {
	let hasFn = true;
	const { f } = await revisitA({ cacheResults: true }, (p) => {
		if (typeof p.clearCache !== 'function') hasFn = false;
		else p.clearCache();
	});
	check(hasFn, 'prompt.clearCache is not a function');
	check(f.of('a').length === 2, `cacheResults: clearCache() then back to 'a': expected a refetch, got ${f.of('a').length} fetches for 'a'`);
});

// ================================================================ stale-while-revalidate
async function swrScenario() {
	vi.useFakeTimers();
	const f = fetcher();
	const m = await startAsync({ cacheResults: true, staleWhileRevalidate: true }, f);
	await typeAndWait(m.input, 'a');
	check(f.of('a').length === 1, `expected one fetch for 'a'; calls: ${J(f.calls.map((x) => x.search))}`);
	f.of('a')[0].resolve(opts('A1'));
	await tick(2000);
	await typeAndWait(m.input, 'b');
	check(f.of('ab').length === 1, `expected one fetch for 'ab'; calls: ${J(f.calls.map((x) => x.search))}`);
	f.of('ab')[0].resolve(opts('AB'));
	await tick(2000);
	backspace(m.input);
	await tick(1000);
	return { ...m, f };
}

test('R24: staleWhileRevalidate serves the cached result and starts a background refetch', async () => {
	const { p, f } = await swrScenario();
	check(f.of('a').length === 2, `cacheResults+staleWhileRevalidate: back to cached 'a' expected a background refetch (2 fetches for 'a'), got ${f.of('a').length}`);
	check(sameVals(p, 'A1'), `cacheResults+staleWhileRevalidate: while the refetch is pending expected cached filteredOptions [opt-A1-*], got ${J(vals(p))}`);
});

test('R25: staleWhileRevalidate background refetch updates filteredOptions and the UI', async () => {
	const { p, f, output } = await swrScenario();
	const bg = f.of('a')[1];
	check(bg, `expected a background refetch for 'a'; calls: ${J(f.calls.map((x) => x.search))}`);
	const mark = output.buffer.length;
	bg.resolve(opts('A2'));
	await tick(2000);
	check(sameVals(p, 'A2'), `background refetch resolved with [opt-A2-*]: expected filteredOptions updated, got ${J(vals(p))}`);
	check(output.buffer.slice(mark).join('').includes('opt-A2-0'), 'background refetch resolved: expected a re-render showing the new results');
});

test('R26: staleWhileRevalidate background refetch updates the cache', async () => {
	const { p, f, input } = await swrScenario();
	const bg = f.of('a')[1];
	check(bg, `expected a background refetch for 'a'; calls: ${J(f.calls.map((x) => x.search))}`);
	bg.resolve(opts('A2'));
	await tick(2000);
	typeKeys(input, 'b');
	await tick(1000);
	for (const c of f.calls) if (!c.settled) c.resolve(opts(String(c.search) === 'ab' ? 'AB2' : String(c.search)));
	await tick(2000);
	backspace(input);
	await tick(1000);
	const pending = f.of('a').filter((c) => !c.settled).length;
	check(sameVals(p, 'A2'), `after the background refetch stored [opt-A2-*], revisiting 'a' expected the updated cached result to be served, got ${J(vals(p))} (pending refetches for 'a': ${pending})`);
});

test('R27: loading is true during the staleWhileRevalidate background fetch', async () => {
	const { p, f } = await swrScenario();
	const bg = f.of('a')[1];
	check(bg && !bg.settled, `expected a pending background refetch for 'a'; calls: ${J(f.calls.map((x) => x.search))}`);
	check(p.loading === true, `background refetch for 'a' in flight: expected loading === true, got ${J(p.loading)}`);
});

// ================================================================ minSearchLength
async function tooShort() {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const m = await startAsync({ minSearchLength: 3 }, f);
	await typeAndWait(m.input, 'ab');
	return { ...m, f };
}

test('R29: input shorter than minSearchLength does not fetch', async () => {
	const { f } = await tooShort();
	const n = f.of('a').length + f.of('ab').length;
	check(n === 0, `minSearchLength 3: typed 'ab' expected no fetch, got fetches for ${J(f.calls.map((c) => c.search))}`);
});

test('R30: input shorter than minSearchLength clears filteredOptions', async () => {
	const { p } = await tooShort();
	check(Array.isArray(p.filteredOptions) && p.filteredOptions.length === 0, `minSearchLength 3: typed 'ab' expected filteredOptions [], got ${J(vals(p))}`);
});

test('R31: input shorter than minSearchLength sets searchTooShort', async () => {
	const { p } = await tooShort();
	check(p.searchTooShort === true, `minSearchLength 3: typed 'ab' expected searchTooShort === true, got ${J(p.searchTooShort)}`);
});

test('R32: searchTooShort clears and fetching resumes once input reaches minSearchLength', async () => {
	const { p, f, input } = await tooShort();
	await typeAndWait(input, 'c');
	check(f.of('abc').length === 1, `minSearchLength 3: typed 'abc' expected a fetch for 'abc', got ${J(f.calls.map((c) => c.search))}`);
	check(!p.searchTooShort, `minSearchLength 3: typed 'abc' expected searchTooShort false, got ${J(p.searchTooShort)}`);
	check(sameVals(p, 'abc'), `minSearchLength 3: typed 'abc' expected filteredOptions [opt-abc-*], got ${J(vals(p))}`);
});

test('R33: empty input always fetches, even with minSearchLength', async () => {
	vi.useFakeTimers();
	const f = fetcher((s) => opts(String(s)));
	const { p, input } = await startAsync({ minSearchLength: 3 }, f);
	check(f.calls.length >= 1, 'minSearchLength 3: expected the initial (empty input) fetch to happen, no call made');
	await typeAndWait(input, 'a');
	const n0 = f.calls.length;
	backspace(input);
	await tick(1000);
	const after = f.calls.slice(n0).map((c) => c.search);
	check(after.length >= 1 && after[after.length - 1] === '', `minSearchLength 3: input cleared back to '' expected a fetch with search '', got ${J(after)}`);
	check(!p.searchTooShort, `minSearchLength 3: empty input expected searchTooShort false, got ${J(p.searchTooShort)}`);
});

// ================================================================ retries
async function failing(extra: Record<string, unknown>, untilMs = 0) {
	vi.useFakeTimers();
	const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
	const m = await startAsync(extra, f);
	typeKeys(m.input, 'x');
	for (let i = 0; i < 200 && f.of('x').length === 0; i++) await tick(10);
	check(f.of('x').length >= 1, `expected a fetch for 'x' within 2000ms; calls: ${J(f.calls.map((c) => c.search))}`);
	const t0 = f.of('x')[0].t;
	if (untilMs) await tickTo(t0 + untilMs);
	return { ...m, f, t0 };
}

test('R34: maxRetries retries a failing fetch up to maxRetries times', async () => {
	const { f } = await failing({ maxRetries: 2, retryDelay: 100 }, 10000);
	check(f.of('x').length === 3, `maxRetries 2, retryDelay 100, fetch always fails: expected 3 attempts (1 + 2 retries), got ${f.of('x').length}`);
});

test('R35: the prompt stays loading during retries', async () => {
	const { p, f, t0 } = await failing({ maxRetries: 2, retryDelay: 1000 });
	await tickTo(t0 + 500);
	const l1 = p.loading;
	const n1 = f.of('x').length;
	await tickTo(t0 + 1500);
	const l2 = p.loading;
	const n2 = f.of('x').length;
	check(n1 === 1 && n2 === 2, `maxRetries 2, retryDelay 1000: expected 1 attempt by +500ms and 2 by +1500ms, got ${n1} and ${n2}`);
	check(l1 === true && l2 === true, `maxRetries 2: between failed attempts expected loading === true, got ${J(l1)} at +500ms and ${J(l2)} at +1500ms`);
});

test('R36: retryCount exposes the retry attempts', async () => {
	const { p, t0 } = await failing({ maxRetries: 2, retryDelay: 1000 });
	await tickTo(t0 + 500);
	const r1 = p.retryCount;
	await tickTo(t0 + 1500);
	const r2 = p.retryCount;
	check(typeof r1 === 'number' && typeof r2 === 'number', `expected retryCount to be a number during retries, got ${J(r1)}, ${J(r2)}`);
	check(r2 > r1 && r2 >= 1, `maxRetries 2, retryDelay 1000: expected retryCount to increase with each retry (sampled ${r1} at +500ms, ${r2} at +1500ms)`);
});

async function retryGaps(extra: Record<string, unknown>) {
	const { f } = await failing({ maxRetries: 3, retryDelay: 200, ...extra }, 10000);
	const ts = f.of('x').map((c) => c.t);
	check(ts.length === 4, `maxRetries 3: expected 4 attempts, got ${ts.length}`);
	return ts.slice(1).map((t, i) => t - ts[i]);
}
const near = (a: number, b: number, tol = 10) => Math.abs(a - b) <= tol;

test('R37: retryBackoff defaults to linear (constant retryDelay)', async () => {
	const g = await retryGaps({});
	check(g.every((d) => near(d, 200)), `retryDelay 200, retryBackoff omitted: expected constant gaps [200,200,200]ms between attempts, got ${J(g)}`);
});

test('R38: retryBackoff exponential doubles the delay each attempt', async () => {
	const g = await retryGaps({ retryBackoff: 'exponential' });
	const firstOk = near(g[0], 200) || near(g[0], 400);
	const doubling = near(g[1], 2 * g[0], 15) && near(g[2], 2 * g[1], 25);
	check(firstOk && doubling, `retryDelay 200, retryBackoff 'exponential': expected gaps doubling from the base delay (e.g. [200,400,800]ms), got ${J(g)}`);
});

test('R39: fallbackOptions are shown once retries are exhausted and loadError is set', async () => {
	const fb = [{ value: 'fb-x-1', label: 'fb-x-1' }, { value: 'fb-x-2', label: 'fb-x-2' }];
	const { p } = await failing({ maxRetries: 1, retryDelay: 100, fallbackOptions: fb }, 5000);
	check(typeof p.loadError === 'string', `retries exhausted: expected loadError to be a string, got ${J(p.loadError)}`);
	check(J(vals(p)) === J(['fb-x-1', 'fb-x-2']), `retries exhausted with fallbackOptions: expected filteredOptions [fb-x-1,fb-x-2], got ${J(vals(p))}`);
});

test('R40: without fallbackOptions filteredOptions is empty on failure', async () => {
	const { p } = await failing({}, 3000);
	check(Array.isArray(p.filteredOptions) && p.filteredOptions.length === 0, `fetch for 'x' failed, no fallbackOptions: expected filteredOptions [], got ${J(vals(p))}`);
	vi.useRealTimers();
	vi.useFakeTimers();
	const f2 = fetcher(() => new Error('initial failure'));
	const m2 = make({ options: f2.fn });
	m2.p.prompt();
	await tick(3000);
	check(Array.isArray(m2.p.filteredOptions) && m2.p.filteredOptions.length === 0, `initial fetch failed, no fallbackOptions: expected filteredOptions [], got ${J(vals(m2.p))}`);
});

// ================================================================ loadingMinDuration
async function startQ(extra: Record<string, unknown>, f: ReturnType<typeof fetcher>) {
	vi.useFakeTimers();
	const m = await startAsync(extra, f);
	await tick(3000);
	typeKeys(m.input, 'q');
	for (let i = 0; i < 200 && f.of('q').length === 0; i++) await tick(10);
	check(f.of('q').length >= 1, `expected a fetch for 'q' within 2000ms; calls: ${J(f.calls.map((c) => c.search))}`);
	return { ...m, t0: f.of('q')[0].t };
}

test('R41: loadingMinDuration keeps loading and defers results until the duration has elapsed', async () => {
	const f = fetcher((s) => opts(String(s)));
	const { p, t0 } = await startQ({ loadingMinDuration: 1000 }, f);
	await tickTo(t0 + 900);
	check(p.loading === true, `loadingMinDuration 1000, fetch resolved at once: expected loading === true at +900ms, got ${J(p.loading)}`);
	check(!J(vals(p)).includes('opt-q-'), `loadingMinDuration 1000: expected results not applied at +900ms, filteredOptions already ${J(vals(p))}`);
	await tickTo(t0 + 1100);
	check(sameVals(p, 'q'), `loadingMinDuration 1000: expected results [opt-q-*] applied by +1100ms, got ${J(vals(p))}`);
	check(p.loading === false, `loadingMinDuration 1000: expected loading === false by +1100ms, got ${J(p.loading)}`);
});

test('R42: loadingMinDuration defaults to 0 (results applied as soon as the fetch resolves)', async () => {
	const f = fetcher((s) => (s === 'q' ? PENDING : opts(String(s))));
	const { p } = await startQ({}, f);
	f.of('q')[0].resolve(opts('q'));
	await tick(5);
	check(sameVals(p, 'q'), `loadingMinDuration omitted: expected results applied within 5ms of resolution, got ${J(vals(p))}`);
	check(p.loading === false, `loadingMinDuration omitted: expected loading === false within 5ms of resolution, got ${J(p.loading)}`);
});

test('R43: a new fetch cancels a pending min-duration timer', async () => {
	const f = fetcher((s) => (s === 'ab' ? PENDING : opts(String(s))));
	vi.useFakeTimers();
	const m = await startAsync({ loadingMinDuration: 1000 }, f);
	await tick(3000);
	typeKeys(m.input, 'a');
	for (let i = 0; i < 200 && f.of('a').length === 0; i++) await tick(10);
	check(f.of('a').length === 1, `expected a fetch for 'a'; calls: ${J(f.calls.map((c) => c.search))}`);
	const t0 = f.of('a')[0].t;
	await tickTo(t0 + 300);
	typeKeys(m.input, 'b');
	for (let i = 0; i < 60 && f.of('ab').length === 0; i++) await tick(10);
	check(f.of('ab').length === 1 && f.of('ab')[0].t < t0 + 1000, `expected the fetch for 'ab' to start before 'a''s min duration ended; calls: ${J(f.calls.map((c) => c.search))}`);
	await tickTo(t0 + 1300);
	check(!J(vals(m.p)).includes('opt-a-'), `loadingMinDuration 1000: fetch 'ab' started while 'a''s result was deferred; expected 'a''s result never applied, filteredOptions = ${J(vals(m.p))}`);
	f.of('ab')[0].resolve(opts('ab'));
	await tick(2000);
	check(sameVals(m.p, 'ab'), `expected the newer fetch 'ab' to be applied, got ${J(vals(m.p))}`);
});

// ================================================================ submit / cancel / close cleanup
type Ender = { name: string; extra?: Record<string, unknown>; end: (m: any, ctl: AbortController) => void };
const ENDERS: Ender[] = [
	{ name: 'submit', end: (m) => submit(m.input) },
	{ name: 'cancel', end: (m) => ctrlC(m.input) },
	{ name: 'close (prompt signal aborted)', end: (_m, ctl) => ctl.abort() },
];

async function endPrompt(m: any, ctl: AbortController, e: Ender) {
	e.end(m, ctl);
	let finished = false;
	m.done.then(() => (finished = true));
	await tick(10);
	check(finished, `${e.name}: prompt() promise did not resolve`);
}

for (const e of ENDERS) {
	test(`R44: ${e.name} aborts the in-flight fetch`, async () => {
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher();
		const m = await startAsync({ signal: ctl.signal }, f);
		await typeAndWait(m.input, 'a');
		const A = f.of('a')[0];
		check(A && !A.settled && A.signal instanceof AbortSignal, `expected a pending fetch for 'a' with an AbortSignal; calls: ${J(f.calls.map((c) => c.search))}`);
		await endPrompt(m, ctl, e);
		check(A.signal.aborted, `${e.name} while the fetch for 'a' was in flight: expected its signal aborted, it was not`);
	});

	test(`R45: ${e.name} clears the debounce timer`, async () => {
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher((s) => opts(String(s)));
		const m = await startAsync({ signal: ctl.signal, debounceMs: 300 }, f);
		typeKeys(m.input, 'a');
		const n1 = f.calls.length;
		await endPrompt(m, ctl, e);
		await tick(5000);
		check(f.calls.length === n1, `typed 'a' then ${e.name} before the debounce elapsed: expected no fetch afterwards, got fetches for ${J(f.calls.slice(n1).map((c) => c.search))}`);
	});

	test(`R46: ${e.name} clears the retry timer`, async () => {
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
		const m = await startAsync({ signal: ctl.signal, maxRetries: 3, retryDelay: 1000 }, f);
		typeKeys(m.input, 'x');
		for (let i = 0; i < 200 && f.of('x').length === 0; i++) await tick(10);
		check(f.of('x').length === 1, `expected one failed fetch for 'x'; calls: ${J(f.calls.map((c) => c.search))}`);
		await tick(100);
		const n1 = f.calls.length;
		await endPrompt(m, ctl, e);
		await tick(10000);
		check(f.calls.length === n1, `fetch for 'x' failed, retry scheduled (retryDelay 1000), then ${e.name}: expected no retry afterwards, got ${f.calls.length - n1} more call(s)`);
	});

	test(`R47: ${e.name} clears the min-duration timer (deferred result never applied or rendered)`, async () => {
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher((s) => opts(String(s)));
		const m = await startAsync({ signal: ctl.signal, loadingMinDuration: 1000 }, f);
		await tick(3000);
		typeKeys(m.input, 'q');
		for (let i = 0; i < 200 && f.of('q').length === 0; i++) await tick(10);
		check(f.of('q').length === 1, `expected a fetch for 'q'; calls: ${J(f.calls.map((c) => c.search))}`);
		await tick(100);
		await endPrompt(m, ctl, e);
		const before = J(vals(m.p));
		const nOut = m.output.buffer.length;
		await tick(5000);
		check(J(vals(m.p)) === before && !before.includes('opt-q-'), `loadingMinDuration 1000, ${e.name} while the result for 'q' was deferred: expected it never applied, filteredOptions ${before} -> ${J(vals(m.p))}`);
		check(m.output.buffer.length === nOut, `${e.name}: expected no output after the prompt closed, got ${J(m.output.buffer.slice(nOut).join('').slice(0, 100))}`);
	});
}

test('R48: submit/cancel/close reset loading', async () => {
	for (const e of ENDERS) {
		vi.useRealTimers();
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher();
		const m = await startAsync({ signal: ctl.signal }, f);
		await typeAndWait(m.input, 'a');
		check(m.p.loading === true, `precondition: fetch for 'a' in flight but loading is ${J(m.p.loading)}`);
		await endPrompt(m, ctl, e);
		check(m.p.loading === false, `${e.name} while loading: expected loading === false afterwards, got ${J(m.p.loading)}`);
	}
});

test('R49: submit/cancel/close reset loadError', async () => {
	for (const e of ENDERS) {
		vi.useRealTimers();
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
		const m = await startAsync({ signal: ctl.signal }, f);
		await typeAndWait(m.input, 'x');
		await tick(2000);
		check(typeof m.p.loadError === 'string' && m.p.loadError !== '', `precondition: fetch for 'x' failed but loadError is ${J(m.p.loadError)}`);
		await endPrompt(m, ctl, e);
		check(!m.p.loadError, `${e.name} after a failed fetch: expected loadError reset, got ${J(m.p.loadError)}`);
	}
});

test('R50: submit/cancel/close reset searchTooShort', async () => {
	for (const e of ENDERS) {
		vi.useRealTimers();
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher((s) => opts(String(s)));
		const m = await startAsync({ signal: ctl.signal, minSearchLength: 3 }, f);
		await typeAndWait(m.input, 'ab');
		check(m.p.searchTooShort === true, `precondition: minSearchLength 3, typed 'ab', but searchTooShort is ${J(m.p.searchTooShort)}`);
		await endPrompt(m, ctl, e);
		check(!m.p.searchTooShort, `${e.name} while searchTooShort: expected searchTooShort reset to false, got ${J(m.p.searchTooShort)}`);
	}
});

test('R51: submit/cancel/close reset retryCount', async () => {
	for (const e of ENDERS) {
		vi.useRealTimers();
		vi.useFakeTimers();
		const ctl = new AbortController();
		const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
		const m = await startAsync({ signal: ctl.signal, maxRetries: 3, retryDelay: 1000 }, f);
		typeKeys(m.input, 'x');
		for (let i = 0; i < 200 && f.of('x').length === 0; i++) await tick(10);
		await tickTo(f.of('x')[0]?.t + 1500);
		check(typeof m.p.retryCount === 'number' && m.p.retryCount >= 1, `precondition: retrying fetch for 'x' but retryCount is ${J(m.p.retryCount)}`);
		await endPrompt(m, ctl, e);
		check(!m.p.retryCount, `${e.name} during retries: expected retryCount reset to 0, got ${J(m.p.retryCount)}`);
	}
});
