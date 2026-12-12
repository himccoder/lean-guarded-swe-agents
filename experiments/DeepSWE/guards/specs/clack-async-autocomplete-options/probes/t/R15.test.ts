// R15: cacheResults avoids refetching searches already fetched; maxCacheSize bounds the cache; clearCache()
// empties it (the next visit fetches again).
import { afterEach, test, vi } from 'vitest';
import { backspace, controlled, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

/** fetch "a" then "ab" (each resolved), then go back to "a" */
async function aThenAbThenA(extra: any, beforeBack?: (p: any) => void) {
	useFake();
	const c = controlled();
	const m = mk({ options: c.fn, debounceMs: 100, cacheResults: true, ...extra });
	m.p.prompt();
	await flush();
	must(c.calls.length >= 1, 'async options: the resolver was never called');
	c.calls[0].d.resolve(opts(''));
	await flush();
	typeText(m.input, 'a');
	await tick(500);
	must(c.callsFor('a').length === 1, `typing "a" should fetch "a" once; fetched ${c.callsFor('a').length} times`);
	c.callsFor('a')[0].d.resolve(opts('a', 'A'));
	await flush();
	typeText(m.input, 'b');
	await tick(500);
	must(c.callsFor('ab').length === 1, `typing "b" should fetch "ab" once; fetched ${c.callsFor('ab').length} times`);
	c.callsFor('ab')[0].d.resolve(opts('ab', 'AB'));
	await flush();
	beforeBack?.(m.p);
	backspace(m.input);
	await tick(500);
	return { ...m, c };
}

test('cacheResults: revisiting fetched searches does not refetch and shows the cached results', async () => {
	const { input, p, c } = await aThenAbThenA({});
	must(c.callsFor('a').length === 1, `cacheResults: going back to "a" must not fetch it again; "a" fetched ${c.callsFor('a').length} times`);
	must(same(p.filteredOptions, opts('a', 'A')), `cacheResults: back to "a" should show the cached "a" result; got ${show(p.filteredOptions)}`);
	typeText(input, 'b');
	await tick(500);
	must(c.callsFor('ab').length === 1, `cacheResults: going back to "ab" must not fetch it again; "ab" fetched ${c.callsFor('ab').length} times`);
	must(same(p.filteredOptions, opts('ab', 'AB')), `cacheResults: back to "ab" should show the cached "ab" result; got ${show(p.filteredOptions)}`);
});

test('maxCacheSize 1: an evicted search is fetched again', async () => {
	const { c } = await aThenAbThenA({ maxCacheSize: 1 });
	must(c.callsFor('a').length === 2, `cacheResults + maxCacheSize 1: after fetching "a" then "ab", going back to "a" should fetch again ("a" evicted); "a" fetched ${c.callsFor('a').length} times`);
});

test('maxCacheSize 2: the two most recent searches stay cached', async () => {
	const { c } = await aThenAbThenA({ maxCacheSize: 2 });
	must(c.callsFor('a').length === 1, `cacheResults + maxCacheSize 2: after fetching "a" then "ab", going back to "a" should be a cache hit; "a" fetched ${c.callsFor('a').length} times`);
});

test('clearCache() forces a refetch', async () => {
	let hasClear = true;
	const { c } = await aThenAbThenA({}, (p) => {
		hasClear = typeof p.clearCache === 'function';
		if (hasClear) p.clearCache();
	});
	must(hasClear, 'AutocompletePrompt should have a clearCache() method');
	must(c.callsFor('a').length === 2, `cacheResults: after clearCache(), going back to "a" should fetch again; "a" fetched ${c.callsFor('a').length} times`);
});
