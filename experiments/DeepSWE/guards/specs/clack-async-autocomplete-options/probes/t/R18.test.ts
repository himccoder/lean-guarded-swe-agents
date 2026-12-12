// R18 (+R19): non-empty input shorter than minSearchLength: no fetch, filteredOptions cleared, searchTooShort true;
// long-enough input fetches again with searchTooShort false; empty input always fetches.
import { afterEach, test, vi } from 'vitest';
import { backspace, controlled, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

test('minSearchLength 3: short input suppressed, long input fetched', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn, debounceMs: 100, minSearchLength: 3 });
	p.prompt();
	await flush();
	must(c.callsFor('').length === 1, `minSearchLength 3: the initial empty input must still be fetched (once); "" fetched ${c.callsFor('').length} times`);
	c.calls[0].d.resolve(opts('', 'init'));
	await flush();
	must(!p.searchTooShort, `minSearchLength 3, empty input: searchTooShort should be false; got ${p.searchTooShort}`);
	must(same(p.filteredOptions, opts('', 'init')), `minSearchLength 3, empty input: the initial result should be applied; got ${show(p.filteredOptions)}`);
	for (const s of ['a', 'ab']) {
		typeText(input, s.slice(-1));
		await tick(500);
		must(c.callsFor(s).length === 0, `minSearchLength 3, input "${s}": must not fetch; fetched ${c.callsFor(s).length} times`);
		must(Array.isArray(p.filteredOptions) && p.filteredOptions.length === 0, `minSearchLength 3, input "${s}": filteredOptions should be cleared; got ${show(p.filteredOptions)}`);
		must(p.searchTooShort === true, `minSearchLength 3, input "${s}": searchTooShort should be true; got ${p.searchTooShort}`);
	}
	typeText(input, 'c');
	await tick(500);
	const cabc = c.callsFor('abc')[0];
	must(cabc, 'minSearchLength 3, input "abc" (length = minSearchLength): should fetch');
	must(!p.searchTooShort, `minSearchLength 3, input "abc": searchTooShort should be false; got ${p.searchTooShort}`);
	cabc.d.resolve(opts('abc'));
	await flush();
	must(same(p.filteredOptions, opts('abc')), `minSearchLength 3: the "abc" result should be applied; got ${show(p.filteredOptions)}`);
	must(c.calls.every((x) => x.search === '' || String(x.search).length >= 3), `minSearchLength 3: no fetch for a non-empty search shorter than 3 expected; searches seen: ${JSON.stringify(c.calls.map((x) => x.search))}`);
});

test('minSearchLength 3: clearing the input back to "" fetches with ""', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn, debounceMs: 100, minSearchLength: 3 });
	p.prompt();
	await flush();
	must(c.calls.length >= 1, 'async options: the resolver was never called');
	c.calls[0].d.resolve(opts('', 'init'));
	await flush();
	typeText(input, 'abc');
	await tick(500);
	c.callsFor('abc')[0]?.d.resolve(opts('abc'));
	await flush();
	for (let i = 0; i < 3; i++) {
		backspace(input);
		await tick(500);
	}
	must(c.callsFor('').length === 2, `minSearchLength 3: clearing the input back to "" must fetch with "" (empty input always fetches); "" fetched ${c.callsFor('').length} times in total`);
	must(!p.searchTooShort, `minSearchLength 3, input cleared to "": searchTooShort should be false; got ${p.searchTooShort}`);
	c.callsFor('')[1]?.d.resolve(opts('', 'again'));
	await flush();
	must(same(p.filteredOptions, opts('', 'again')), `the result of the "" refetch should be applied; got ${show(p.filteredOptions)}`);
});
