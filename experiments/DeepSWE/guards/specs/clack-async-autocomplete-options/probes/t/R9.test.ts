// R9 (+R10, R11): only the latest fetch result may be applied (stale results, stale errors and stale AbortErrors
// never update state); starting a new fetch aborts the previous signal; a non-SWR cache hit or entering
// searchTooShort invalidates the in-flight fetch (signal aborted, late result discarded).
import { afterEach, test, vi } from 'vitest';
import { backspace, controlled, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

async function twoFetches(extra: any = {}, honorAbort = false) {
	useFake();
	const c = controlled({ honorAbort });
	const m = mk({ options: c.fn, debounceMs: 100, ...extra });
	m.p.prompt();
	await flush();
	c.calls[0].d.resolve(opts('', 'init'));
	await flush();
	typeText(m.input, 'a');
	await tick(1000);
	typeText(m.input, 'b');
	await tick(1000);
	const ca = c.callsFor('a')[0];
	const cab = c.callsFor('ab')[0];
	must(ca && cab, `debounceMs 100: typing "a", waiting 1 s, typing "b", waiting 1 s should fetch "a" then "ab"; searches seen: ${JSON.stringify(c.calls.map((x) => x.search))}`);
	return { ...m, c, ca, cab };
}

test('late result of a superseded fetch is ignored', async () => {
	const { p, ca, cab } = await twoFetches();
	cab.d.resolve(opts('ab', 'new'));
	await flush();
	must(same(p.filteredOptions, opts('ab', 'new')), `latest fetch "ab" resolved: filteredOptions should be its result; got ${show(p.filteredOptions)}`);
	ca.d.resolve(opts('a', 'stale'));
	await flush();
	must(same(p.filteredOptions, opts('ab', 'new')), `stale fetch "a" resolved after "ab": filteredOptions must stay the "ab" result; got ${show(p.filteredOptions)}`);
	must(!p.loading, `stale fetch "a" resolved after "ab" completed: loading must stay false; got ${p.loading}`);
});

test('stale result arriving first does not update state', async () => {
	const { p, ca, cab } = await twoFetches();
	ca.d.resolve(opts('a', 'stale'));
	await flush();
	must(!same(p.filteredOptions, opts('a', 'stale')), `stale fetch "a" resolved while "ab" is in flight: its result must not be applied; got ${show(p.filteredOptions)}`);
	must(p.loading === true, `stale fetch "a" resolved while "ab" is in flight: loading must stay true; got ${p.loading}`);
	cab.d.resolve(opts('ab', 'new'));
	await flush();
	must(same(p.filteredOptions, opts('ab', 'new')), `latest fetch "ab" resolved: filteredOptions should be its result; got ${show(p.filteredOptions)}`);
});

test('stale rejection does not set loadError', async () => {
	const { p, ca, cab } = await twoFetches();
	ca.d.reject(new Error('stale failure'));
	await flush();
	must(!p.loadError, `stale fetch "a" rejected while "ab" is in flight: loadError must not be set; got ${JSON.stringify(p.loadError)}`);
	must(p.loading === true, `stale fetch "a" rejected while "ab" is in flight: loading must stay true; got ${p.loading}`);
	cab.d.resolve(opts('ab', 'new'));
	await flush();
	must(same(p.filteredOptions, opts('ab', 'new')) && !p.loadError, `latest fetch "ab" resolved: expected its result and no loadError; got ${show(p.filteredOptions)} loadError=${JSON.stringify(p.loadError)}`);
});

test('resolver honoring the signal: the aborted stale fetch (AbortError) does not end loading of the newer fetch', async () => {
	const { p, cab } = await twoFetches({}, true);
	await flush();
	must(p.loading === true, `the superseded "a" fetch was aborted and rejected with AbortError while "ab" is in flight: loading must stay true (stale results never update state); got ${p.loading}`);
	must(!p.loadError, `an aborted stale fetch must not set loadError; got ${JSON.stringify(p.loadError)}`);
	cab.d.resolve(opts('ab', 'new'));
	await flush();
	must(same(p.filteredOptions, opts('ab', 'new')) && !p.loading, `"ab" resolved: expected its result and loading false; got ${show(p.filteredOptions)} loading=${p.loading}`);
});

test('starting a new fetch aborts the previous signal', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn, debounceMs: 100 });
	p.prompt();
	await flush();
	const c0 = c.calls[0];
	must(c0, 'async options: the resolver was never called');
	must(c0.signal instanceof AbortSignal, 'the resolver should receive { signal: AbortSignal } as its second argument');
	typeText(input, 'a');
	await tick(1000);
	const ca = c.callsFor('a')[0];
	must(ca, 'typing "a" did not start a fetch');
	must(c0.signal?.aborted === true, 'when the "a" fetch started, the signal of the still pending initial fetch should be aborted');
	typeText(input, 'b');
	await tick(1000);
	const cab = c.callsFor('ab')[0];
	must(cab, 'typing "b" did not start a fetch for "ab"');
	must(ca.signal?.aborted === true, 'when the "ab" fetch started, the signal of the previous ("a") fetch should be aborted');
	must(cab.signal?.aborted === false, 'the signal of the latest ("ab") fetch must not be aborted');
});

test('non-SWR cache hit while a fetch is in flight invalidates it', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn, debounceMs: 100, cacheResults: true });
	p.prompt();
	await flush();
	c.calls[0].d.resolve(opts('', 'init'));
	await flush();
	typeText(input, 'a');
	await tick(1000);
	const ca = c.callsFor('a')[0];
	must(ca, 'typing "a" did not start a fetch');
	ca.d.resolve(opts('a', 'cached'));
	await flush();
	typeText(input, 'b');
	await tick(1000);
	const cab = c.callsFor('ab')[0];
	must(cab, 'typing "b" did not start a fetch for "ab"');
	backspace(input);
	await tick(1000);
	must(c.callsFor('a').length === 1, `cacheResults (no SWR): going back to cached "a" must not fetch again; "a" fetched ${c.callsFor('a').length} times`);
	must(cab.signal?.aborted === true, 'cache hit for "a" while the "ab" fetch is in flight: the "ab" signal should be aborted');
	must(same(p.filteredOptions, opts('a', 'cached')), `cache hit for "a": filteredOptions should be the cached "a" result; got ${show(p.filteredOptions)}`);
	cab.d.resolve(opts('ab', 'late'));
	await flush();
	must(same(p.filteredOptions, opts('a', 'cached')), `the invalidated "ab" fetch resolved late: its result must be discarded; got ${show(p.filteredOptions)}`);
	must(!p.loading, `after a non-SWR cache hit nothing is in flight: loading should be false; got ${p.loading}`);
});

test('entering searchTooShort while a fetch is in flight invalidates it', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn, debounceMs: 100, minSearchLength: 2 });
	p.prompt();
	await flush();
	c.calls[0].d.resolve(opts('', 'init'));
	await flush();
	typeText(input, 'ab');
	await tick(1000);
	const cab = c.callsFor('ab')[0];
	must(cab, 'typing "ab" (minSearchLength 2) did not start a fetch');
	backspace(input);
	await tick(1000);
	must(p.searchTooShort === true, `input "a" with minSearchLength 2: searchTooShort should be true; got ${p.searchTooShort}`);
	must(cab.signal?.aborted === true, 'entering searchTooShort while the "ab" fetch is in flight: the "ab" signal should be aborted');
	cab.d.resolve(opts('ab', 'late'));
	await flush();
	must(Array.isArray(p.filteredOptions) && p.filteredOptions.length === 0, `the invalidated "ab" fetch resolved late: filteredOptions must stay empty (searchTooShort); got ${show(p.filteredOptions)}`);
	must(p.searchTooShort === true, `the late "ab" result must not reset searchTooShort; got ${p.searchTooShort}`);
	must(!p.loading, `searchTooShort with nothing in flight: loading should be false; got ${p.loading}`);
});
