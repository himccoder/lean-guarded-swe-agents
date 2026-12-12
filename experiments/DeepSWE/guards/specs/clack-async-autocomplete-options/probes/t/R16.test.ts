// R16: staleWhileRevalidate (with cacheResults) serves cached results immediately, refetches in the background
// with loading true, and the background result updates filteredOptions, the rendered UI and the cache.
import { afterEach, test, vi } from 'vitest';
import { backspace, controlled, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

test('SWR revisit of a cached search', async () => {
	useFake();
	const c = controlled();
	const { input, output, p } = mk({ options: c.fn, debounceMs: 100, cacheResults: true, staleWhileRevalidate: true });
	p.prompt();
	await flush();
	must(c.calls.length >= 1, 'async options: the resolver was never called');
	c.calls[0].d.resolve(opts(''));
	await flush();
	typeText(input, 'a');
	await tick(500);
	must(c.callsFor('a').length === 1, `typing "a" should fetch "a" once; fetched ${c.callsFor('a').length} times`);
	c.callsFor('a')[0].d.resolve(opts('a', 'v1'));
	await flush();
	typeText(input, 'b');
	await tick(500);
	must(c.callsFor('ab').length === 1, `typing "b" should fetch "ab" once; fetched ${c.callsFor('ab').length} times`);
	c.callsFor('ab')[0].d.resolve(opts('ab', 'v1'));
	await flush();
	backspace(input);
	await tick(500);
	must(same(p.filteredOptions, opts('a', 'v1')), `staleWhileRevalidate: back to cached "a" should show the cached result while revalidating; got ${show(p.filteredOptions)}`);
	must(c.callsFor('a').length === 2, `staleWhileRevalidate: back to cached "a" should trigger a background refetch of "a"; "a" fetched ${c.callsFor('a').length} times`);
	must(p.loading === true, `staleWhileRevalidate: loading should be true during the background fetch; got ${p.loading}`);
	const mark = output.buffer.length;
	c.callsFor('a')[1].d.resolve(opts('a', 'v2'));
	await flush();
	must(same(p.filteredOptions, opts('a', 'v2')), `staleWhileRevalidate: the background result should update filteredOptions; got ${show(p.filteredOptions)}`);
	must(!p.loading, `staleWhileRevalidate: loading should be false after the background fetch completed; got ${p.loading}`);
	must(output.text(mark).includes('a~v21'), `staleWhileRevalidate: the background result should re-render the UI; new output: ${JSON.stringify(output.text(mark)).slice(0, 160)}`);
	typeText(input, 'b');
	await tick(500);
	for (const x of c.callsFor('ab').slice(1)) x.d.resolve(opts('ab', 'v2'));
	await flush();
	backspace(input);
	await tick(500);
	must(same(p.filteredOptions, opts('a', 'v2')), `staleWhileRevalidate: the background result should also update the cache (back to "a" again should immediately show v2); got ${show(p.filteredOptions)}`);
});
