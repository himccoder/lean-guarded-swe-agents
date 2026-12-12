// R25: loadingMinDuration keeps loading true and defers applying the result until that long after the fetch
// started; a result arriving later is applied at once; a new fetch cancels the pending min-duration timer.
import { afterEach, test, vi } from 'vitest';
import { controlled, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

test('loadingMinDuration 1000: fast result is deferred until 1000 ms after the fetch started', async () => {
	useFake();
	const c = controlled();
	const t0 = Date.now();
	const { p } = mk({ options: c.fn, loadingMinDuration: 1000 });
	p.prompt();
	await flush();
	await tick(200);
	c.calls[0].d.resolve(opts('', 'A'));
	await tick(300);
	must(p.loading === true, `loadingMinDuration 1000: 500 ms after the fetch started (resolved at 200 ms) loading should still be true; got ${p.loading}`);
	must(!same(p.filteredOptions, opts('', 'A')), `loadingMinDuration 1000: the result must not be applied before 1000 ms; at 500 ms filteredOptions were ${show(p.filteredOptions)}`);
	await tick(400);
	must(p.loading === true, `loadingMinDuration 1000: at 900 ms loading should still be true; got ${p.loading}`);
	must(!same(p.filteredOptions, opts('', 'A')), `loadingMinDuration 1000: the result must not be applied before 1000 ms; at 900 ms filteredOptions were ${show(p.filteredOptions)}`);
	await tick(250);
	const dt = Date.now() - t0;
	must(p.loading === false, `loadingMinDuration 1000: at ${dt} ms loading should be false; got ${p.loading}`);
	must(same(p.filteredOptions, opts('', 'A')), `loadingMinDuration 1000: at ${dt} ms the result should be applied; got ${show(p.filteredOptions)}`);
});

test('loadingMinDuration 1000: a result slower than the minimum is applied at once', async () => {
	useFake();
	const c = controlled();
	const { p } = mk({ options: c.fn, loadingMinDuration: 1000 });
	p.prompt();
	await flush();
	await tick(1500);
	must(p.loading === true, `fetch still pending at 1500 ms: loading should be true; got ${p.loading}`);
	c.calls[0].d.resolve(opts('', 'B'));
	await tick(20);
	must(p.loading === false && same(p.filteredOptions, opts('', 'B')), `loadingMinDuration 1000: the fetch took 1500 ms, so its result should be applied right away; loading ${p.loading}, filteredOptions ${show(p.filteredOptions)}`);
});

test('a new fetch cancels the pending min-duration timer', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn, debounceMs: 100, loadingMinDuration: 1000 });
	p.prompt();
	await flush();
	c.calls[0].d.resolve(opts('', 'OLD'));
	await tick(100);
	typeText(input, 'z');
	await tick(150);
	must(c.callsFor('z').length === 1, 'typing "z" did not start a fetch');
	await tick(1500);
	must(!same(p.filteredOptions, opts('', 'OLD')), `a new fetch ("z") was started before the min-duration timer of the first fetch fired; the first result must not be applied afterwards, got ${show(p.filteredOptions)}`);
	must(p.loading === true, `fetch "z" is still pending: loading should be true; got ${p.loading}`);
});
