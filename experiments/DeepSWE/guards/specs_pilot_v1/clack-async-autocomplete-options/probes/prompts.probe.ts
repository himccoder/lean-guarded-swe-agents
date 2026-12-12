// Guard probes for the autocomplete / autocompleteMultiselect wrappers (packages/prompts).
// Copied in-repo as packages/prompts/test/zz_guard_*.test.ts by probes/lib.sh; '@clack/core' is aliased to
// packages/core/src so the agent's current core source is used. Tests are named "<ID>: ...".
// Observations go through public surfaces only: calls of the user's async options function, the rendered
// output, and (when the wrapper binds it, as the existing `this: AutocompletePrompt` options type does) the
// prompt instance seen as `this` inside the options function.
import { Readable, Writable } from 'node:stream';
import { afterEach, test, vi } from 'vitest';
import { autocomplete, autocompleteMultiselect } from '../src/autocomplete.js';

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

afterEach(() => {
	vi.clearAllTimers();
	vi.useRealTimers();
});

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
const tick = (ms: number) => vi.advanceTimersByTimeAsync(ms);
async function tickTo(t: number) {
	const d = t - Date.now();
	if (d > 0) await tick(d);
}
const strip = (s: string) => s.replace(/\x1b\[[0-9;?]*[ -/]*[@-~]/g, '');
const opts = (s: string, n = 2) =>
	Array.from({ length: n }, (_, i) => ({ value: `opt-${s}-${i}`, label: `opt-${s}-${i}` }));

function typeKeys(input: Readable, s: string) {
	for (const ch of s) input.emit('keypress', ch, { name: ch, sequence: ch });
}
function backspace(input: Readable) {
	input.emit('keypress', '', { name: 'backspace' });
}

const PENDING = Symbol('pending');
type Call = { search: any; t: number; settled: boolean; resolve: (v: any) => void };
function fetcher(auto: (search: any) => any) {
	const calls: Call[] = [];
	let self: any;
	const fn = function (this: any, search: any, _arg2: any) {
		if (this && typeof this === 'object' && 'filteredOptions' in this) self = this;
		let resolve!: (v: any) => void;
		let reject!: (e: any) => void;
		const promise = new Promise((res, rej) => {
			resolve = res;
			reject = rej;
		});
		const c: Call = { search, t: Date.now(), settled: false, resolve: (v) => ((c.settled = true), resolve(v)) };
		calls.push(c);
		const r = auto(search);
		if (r !== PENDING) {
			if (r instanceof Error) {
				c.settled = true;
				reject(r);
			} else c.resolve(r);
		}
		return promise;
	};
	return { fn, calls, of: (s: string) => calls.filter((c) => c.search === s), self: () => self };
}

type W = 'autocomplete' | 'autocompleteMultiselect';
const WRAPPERS: W[] = ['autocomplete', 'autocompleteMultiselect'];

function start(w: W, f: ReturnType<typeof fetcher>, extra: Record<string, unknown>) {
	const input = new MockReadable();
	const output = new MockWritable();
	const base = { message: 'Pick one', options: f.fn, input, output, ...extra } as any;
	try {
		if (w === 'autocomplete') autocomplete(base);
		else autocompleteMultiselect(base);
	} catch (e: any) {
		fail(`${w}({options: <async fn>, ...}) threw: ${e?.name}: ${e?.message}`);
	}
	const text = (from = 0) => strip(output.buffer.slice(from).join(''));
	const nudge = () => output.emit('resize'); // re-render without changing state
	return { input, output, text, nudge };
}

async function settleStart(w: W, f: ReturnType<typeof fetcher>, extra: Record<string, unknown>) {
	vi.useFakeTimers();
	const m = start(w, f, extra);
	await tick(3000);
	return m;
}
async function waitCall(f: ReturnType<typeof fetcher>, s: string, max = 2000) {
	for (let i = 0; i < max / 10 && f.of(s).length === 0; i++) await tick(10);
	check(f.of(s).length >= 1, `expected a fetch for '${s}'; calls: ${J(f.calls.map((c) => c.search))}`);
	return f.of(s)[0].t;
}
const filtered = (f: ReturnType<typeof fetcher>) => {
	const s = f.self();
	return s && Array.isArray(s.filteredOptions) ? s.filteredOptions.map((o: any) => o?.value) : undefined;
};

// ---------------------------------------------------------------- pass-through of each async option
type PassCheck = { opt: string; run: (w: W) => Promise<void> };
const PASS: PassCheck[] = [
	{
		opt: 'debounceMs',
		run: async (w) => {
			const f = fetcher((s) => opts(String(s)));
			const m = await settleStart(w, f, { debounceMs: 500 });
			typeKeys(m.input, 'q');
			await tick(450);
			check(f.of('q').length === 0, `${w}({debounceMs: 500}): a fetch for 'q' happened within 450ms of the keystroke`);
			await tick(100);
			check(f.of('q').length === 1, `${w}({debounceMs: 500}): expected one fetch for 'q' by 550ms, got ${f.of('q').length}`);
		},
	},
	{
		opt: 'cacheResults',
		run: async (w) => {
			const f = fetcher((s) => opts(String(s)));
			const m = await settleStart(w, f, { cacheResults: true });
			typeKeys(m.input, 'a');
			await tick(1000);
			typeKeys(m.input, 'b');
			await tick(1000);
			backspace(m.input);
			await tick(1000);
			check(f.of('a').length === 1, `${w}({cacheResults: true}): typed 'a','ab', back to 'a': expected no refetch of 'a', got ${f.of('a').length} fetches`);
		},
	},
	{
		opt: 'maxCacheSize',
		run: async (w) => {
			const f = fetcher((s) => opts(String(s)));
			const m = await settleStart(w, f, { cacheResults: true, maxCacheSize: 1 });
			typeKeys(m.input, 'a');
			await tick(1000);
			typeKeys(m.input, 'b');
			await tick(1000);
			backspace(m.input);
			await tick(1000);
			check(f.of('a').length === 2, `${w}({cacheResults: true, maxCacheSize: 1}): back to 'a' expected a refetch ('a' evicted), got ${f.of('a').length} fetches`);
		},
	},
	{
		opt: 'minSearchLength',
		run: async (w) => {
			const f = fetcher((s) => opts(String(s)));
			const m = await settleStart(w, f, { minSearchLength: 3 });
			typeKeys(m.input, 'ab');
			await tick(1000);
			check(f.of('a').length + f.of('ab').length === 0, `${w}({minSearchLength: 3}): typed 'ab', expected no fetch, got ${J(f.calls.map((c) => c.search))}`);
		},
	},
	{
		opt: 'maxRetries',
		run: async (w) => {
			const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
			const m = await settleStart(w, f, { maxRetries: 2, retryDelay: 100 });
			typeKeys(m.input, 'x');
			await tick(5000);
			check(f.of('x').length === 3, `${w}({maxRetries: 2, retryDelay: 100}), fetch always fails: expected 3 attempts, got ${f.of('x').length}`);
		},
	},
	{
		opt: 'retryDelay',
		run: async (w) => {
			const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
			const m = await settleStart(w, f, { maxRetries: 1, retryDelay: 2500 });
			typeKeys(m.input, 'x');
			const t0 = await waitCall(f, 'x');
			await tickTo(t0 + 2400);
			const n1 = f.of('x').length;
			await tickTo(t0 + 2600);
			const n2 = f.of('x').length;
			check(n1 === 1 && n2 === 2, `${w}({maxRetries: 1, retryDelay: 2500}): expected the retry between +2400ms and +2600ms, attempts were ${n1} at +2400ms and ${n2} at +2600ms`);
		},
	},
	{
		opt: 'retryBackoff',
		run: async (w) => {
			const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
			const m = await settleStart(w, f, { maxRetries: 2, retryDelay: 300, retryBackoff: 'exponential' });
			typeKeys(m.input, 'x');
			await waitCall(f, 'x');
			await tick(10000);
			const ts = f.of('x').map((c) => c.t);
			const g = ts.slice(1).map((t, i) => t - ts[i]);
			check(ts.length === 3 && Math.abs(g[1] - 2 * g[0]) <= 15, `${w}({maxRetries: 2, retryDelay: 300, retryBackoff: 'exponential'}): expected the 2nd retry gap to be double the 1st, gaps were ${J(g)}`);
		},
	},
	{
		opt: 'staleWhileRevalidate',
		run: async (w) => {
			const f = fetcher((s) => opts(String(s)));
			const m = await settleStart(w, f, { cacheResults: true, staleWhileRevalidate: true });
			typeKeys(m.input, 'a');
			await tick(1000);
			typeKeys(m.input, 'b');
			await tick(1000);
			backspace(m.input);
			await tick(1000);
			check(f.of('a').length === 2, `${w}({cacheResults: true, staleWhileRevalidate: true}): back to cached 'a' expected a background refetch (2 fetches), got ${f.of('a').length}`);
		},
	},
	{
		opt: 'fallbackOptions',
		run: async (w) => {
			const f = fetcher((s) => (s === 'x' ? new Error('boom') : opts(String(s))));
			const fb = [{ value: 'fbx1', label: 'FALLBACKx1' }];
			const m = await settleStart(w, f, { fallbackOptions: fb });
			typeKeys(m.input, 'x');
			await tick(10000);
			m.nudge();
			const inst = filtered(f);
			const shown = (inst && J(inst) === J(['fbx1'])) || m.text().includes('FALLBACKx1');
			check(shown, `${w}({fallbackOptions: [FALLBACKx1]}), fetch failed: expected the fallback option in filteredOptions/rendered list, filteredOptions=${J(inst)}`);
		},
	},
	{
		opt: 'loadingMinDuration',
		run: async (w) => {
			const f = fetcher((s) => (s === 'q' ? [{ value: 'lmdq', label: 'LMDq' }] : opts(String(s))));
			const m = await settleStart(w, f, { loadingMinDuration: 1500 });
			const mark = m.output.buffer.length;
			typeKeys(m.input, 'q');
			const t0 = await waitCall(f, 'q');
			await tickTo(t0 + 700);
			m.nudge();
			const early = filtered(f);
			check(!m.text(mark).includes('LMDq') && !(early ?? []).includes('lmdq'), `${w}({loadingMinDuration: 1500}): fetch resolved at once but its result was already shown/applied at +700ms`);
			await tickTo(t0 + 1700);
			m.nudge();
			const late = filtered(f);
			check(m.text(mark).includes('LMDq') || (late ?? []).includes('lmdq'), `${w}({loadingMinDuration: 1500}): expected the result shown by +1700ms`);
		},
	},
];

for (const [id, w] of [
	['R52', 'autocomplete'],
	['R53', 'autocompleteMultiselect'],
] as [string, W][]) {
	for (const pc of PASS) {
		test(`${id}: ${w} passes ${pc.opt} through to the core prompt`, async () => {
			await pc.run(w);
		});
	}
}

// ---------------------------------------------------------------- messages
for (const w of WRAPPERS) {
	test(`R54: ${w} shows "Type at least N characters" when the search is too short`, async () => {
		const f = fetcher((s) => opts(String(s)));
		const m = await settleStart(w, f, { minSearchLength: 3 });
		const mark = m.output.buffer.length;
		typeKeys(m.input, 'ab');
		await tick(1000);
		m.nudge();
		const t = m.text(mark);
		check(t.includes('Type at least 3 characters'), `${w}({minSearchLength: 3}), typed 'ab': expected "Type at least 3 characters" in the output, got ${J(t.slice(-200))}`);
	});

	test(`R55: ${w} honors loadingMessage`, async () => {
		const f = fetcher((s) => (s === 'a' || s === '' ? PENDING : opts(String(s))));
		vi.useFakeTimers();
		const m = start(w, f, { loadingMessage: 'Fetching fruits ZQ' });
		await tick(0);
		m.nudge();
		typeKeys(m.input, 'a');
		await tick(1000);
		m.nudge();
		const t = m.text();
		check(f.calls.length >= 1, `${w}: async options function never called`);
		check(t.includes('Fetching fruits ZQ'), `${w}({loadingMessage: 'Fetching fruits ZQ'}) with a fetch in flight: expected the message in the output, got ${J(t.slice(-200))}`);
	});

	test(`R56: ${w} honors noResultsMessage`, async () => {
		const f = fetcher((s) => (s === 'zz' ? [] : opts(String(s))));
		const m = await settleStart(w, f, { noResultsMessage: 'Nothing found ZQ' });
		const mark = m.output.buffer.length;
		typeKeys(m.input, 'zz');
		await tick(2000);
		m.nudge();
		const t = m.text(mark);
		check(f.of('zz').length >= 1, `${w}: expected a fetch for 'zz'; calls ${J(f.calls.map((c) => c.search))}`);
		check(t.includes('Nothing found ZQ'), `${w}({noResultsMessage: 'Nothing found ZQ'}), fetch for 'zz' returned []: expected the message in the output, got ${J(t.slice(-200))}`);
	});
}
