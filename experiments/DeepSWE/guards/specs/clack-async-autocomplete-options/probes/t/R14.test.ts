// R14: typed fetches are debounced by debounceMs (each keystroke restarts the wait; one fetch for the final text);
// when debounceMs is omitted the window is between 100 and 300 ms.
import { afterEach, test, vi } from 'vitest';
import { controlled, flush, mk, must, opts, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

async function started(extra: any) {
	useFake();
	const c = controlled();
	const m = mk({ options: c.fn, ...extra });
	m.p.prompt();
	await flush();
	must(c.calls.length >= 1, 'async options: the resolver was never called');
	c.calls[0].d.resolve(opts(''));
	await flush();
	return { ...m, c, n0: c.calls.length };
}

test('debounceMs 500: one fetch for the final text, 500 ms after the last keystroke', async () => {
	const { input, c, n0 } = await started({ debounceMs: 500 });
	typeText(input, 'a');
	await tick(300);
	typeText(input, 'b');
	await tick(300);
	must(c.calls.length === n0, `debounceMs 500: typed "a", then "b" 300 ms later: no fetch expected 300 ms after the last keystroke; got fetches for ${JSON.stringify(c.calls.slice(n0).map((x) => x.search))}`);
	await tick(250);
	const extra = c.calls.slice(n0).map((x) => x.search);
	must(extra.length === 1 && extra[0] === 'ab', `debounceMs 500: exactly one fetch, for "ab", expected 550 ms after the last keystroke; got fetches for ${JSON.stringify(extra)}`);
});

test('debounceMs 1000 is honored', async () => {
	const { input, c, n0 } = await started({ debounceMs: 1000 });
	typeText(input, 'xy');
	await tick(900);
	must(c.calls.length === n0, `debounceMs 1000: no fetch expected 900 ms after typing "xy"; got fetches for ${JSON.stringify(c.calls.slice(n0).map((x) => x.search))}`);
	await tick(200);
	const extra = c.calls.slice(n0).map((x) => x.search);
	must(extra.length === 1 && extra[0] === 'xy', `debounceMs 1000: one fetch for "xy" expected 1100 ms after typing; got fetches for ${JSON.stringify(extra)}`);
});

test('default debounce window (debounceMs omitted) is 100-300 ms', async () => {
	const { input, c, n0 } = await started({});
	typeText(input, 'x');
	await tick(90);
	must(c.calls.length === n0, `debounceMs omitted: no fetch expected 90 ms after typing (default must be >= 100 ms); got fetches for ${JSON.stringify(c.calls.slice(n0).map((x) => x.search))}`);
	await tick(220);
	const extra = c.calls.slice(n0).map((x) => x.search);
	must(extra.length === 1 && extra[0] === 'x', `debounceMs omitted: one fetch for "x" expected by 310 ms after typing (default must be <= 300 ms); got fetches for ${JSON.stringify(extra)}`);
});
