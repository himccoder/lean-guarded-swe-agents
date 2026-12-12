// Shared helpers for the guard probes (copied next to each probe test file at run time).
import { Readable, Writable } from 'node:stream';
import { vi } from 'vitest';

export class In extends Readable {
	_read() {}
}

export class Out extends Writable {
	buffer: string[] = [];
	isTTY = false;
	columns = 80;
	rows = 40;
	_write(chunk: any, _enc: any, cb: (e?: Error | null) => void) {
		this.buffer.push(chunk.toString());
		cb();
	}
	text(from = 0): string {
		return strip(this.buffer.slice(from).join(''));
	}
}

export const strip = (s: string) => s.replace(/\x1b\[[0-9;?]*[ -/]*[@-~]/g, '').replace(/\x1b[78]/g, '');

export function must(cond: unknown, msg: string): void {
	if (!cond) throw new Error(msg);
}

export function useFake() {
	vi.useFakeTimers({
		toFake: [
			'setTimeout',
			'clearTimeout',
			'setInterval',
			'clearInterval',
			'setImmediate',
			'clearImmediate',
			'Date',
			'performance',
		] as any,
	});
}

export async function tick(ms: number) {
	await vi.advanceTimersByTimeAsync(ms);
}

/** let pending promise callbacks (and 0 ms timers) run without advancing the clock */
export async function flush() {
	for (let i = 0; i < 10; i++) await vi.advanceTimersByTimeAsync(0);
}

export function deferred<T = any>() {
	let resolve!: (v: T) => void;
	let reject!: (e: any) => void;
	const promise = new Promise<T>((r, j) => {
		resolve = r;
		reject = j;
	});
	return { promise, resolve, reject };
}

export interface Call {
	search: any;
	ctx: any;
	signal: AbortSignal | undefined;
	abortedAtCall: boolean | undefined;
	t: number;
	d: ReturnType<typeof deferred<any[]>>;
	nargs: number;
}

/** async resolver whose every call returns a pending promise that the test settles by hand */
export function controlled(o: { honorAbort?: boolean } = {}) {
	const calls: Call[] = [];
	const fn = function (this: any, search: any, ctx: any) {
		const d = deferred<any[]>();
		const call: Call = {
			search,
			ctx,
			signal: ctx?.signal,
			abortedAtCall: ctx?.signal?.aborted,
			t: Date.now(),
			d,
			nargs: arguments.length,
		};
		if (o.honorAbort && ctx?.signal && typeof ctx.signal.addEventListener === 'function') {
			ctx.signal.addEventListener('abort', () => d.reject(new DOMException('The operation was aborted', 'AbortError')));
		}
		calls.push(call);
		return d.promise;
	};
	return {
		fn,
		calls,
		last: () => calls[calls.length - 1],
		callsFor: (s: string) => calls.filter((c) => c.search === s),
	};
}

/** option list whose labels/values all contain `s`, so any substring filter keeps them */
export function opts(s: string, tag = 'r', n = 2) {
	return Array.from({ length: n }, (_, i) => ({ value: `${s}~${tag}${i + 1}`, label: `${s}~${tag}${i + 1}` }));
}

export const vals = (a: any) => (Array.isArray(a) ? a.map((o: any) => o?.value) : a);
export const same = (a: any, b: any) => JSON.stringify(vals(a)) === JSON.stringify(vals(b));
export const show = (a: any) => JSON.stringify(vals(a));

export function typeText(input: any, s: string) {
	for (const ch of s) input.emit('keypress', ch, { name: ch });
}
export function backspace(input: any, n = 1) {
	for (let i = 0; i < n; i++) input.emit('keypress', '', { name: 'backspace' });
}
export function enter(input: any) {
	input.emit('keypress', '', { name: 'return' });
}
export function down(input: any) {
	input.emit('keypress', '', { name: 'down' });
}
/** cancel the prompt (Escape is a built-in cancel alias in @clack/core settings) */
export function esc(input: any) {
	input.emit('keypress', '', { name: 'escape' });
}

/** render used for core-prompt probes: shows loading flag, option labels and the input */
export function coreRender(this: any) {
	const labels = (this.filteredOptions ?? []).map((o: any) => o.label ?? String(o.value)).join(',');
	return `${this.loading ? '[LOADING] ' : ''}opts:${labels}|in:${this.userInput}`;
}

import { AutocompletePrompt } from '@clack/core';

/** construct a core AutocompletePrompt with mock streams; extra = options passed to the constructor */
export function mk(extra: any) {
	const input = new In();
	const output = new Out();
	const p: any = new AutocompletePrompt({ input, output, render: coreRender, ...extra } as any);
	return { input, output, p };
}

/** start the prompt; returns the prompt() promise */
export function start(p: any) {
	return p.prompt();
}

/** advance the fake clock to absolute time t (no-op if already past) */
export async function tickTo(t: number) {
	const now = Date.now();
	if (t > now) await tick(t - now);
}

/** advance in steps until cond() holds or maxMs elapsed */
export async function until(cond: () => unknown, maxMs = 2000, step = 25) {
	for (let waited = 0; waited <= maxMs && !cond(); waited += step) await tick(step);
	return !!cond();
}
