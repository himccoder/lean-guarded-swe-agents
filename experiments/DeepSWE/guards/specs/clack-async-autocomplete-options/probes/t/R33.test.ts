// R33: the autocomplete / autocompleteMultiselect wrappers accept async options, pass the async options through to
// the core prompt, show "Type at least N characters" when the input is too short, and honor the loadingMessage and
// noResultsMessage overrides.
import { afterEach, test, vi } from 'vitest';
import { autocomplete, autocompleteMultiselect } from '@clack/prompts';
import { In, Out, controlled, enter, esc, flush, must, opts, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

const wrappers: [string, any][] = [['autocomplete', autocomplete], ['autocompleteMultiselect', autocompleteMultiselect]];

function run(fn: any, extra: any) {
	const input: any = new In();
	const output = new Out();
	const c = controlled();
	const pr = fn({ message: 'Pick', input, output, options: c.fn, ...extra });
	return { input, output, c, pr };
}

for (const [name, fn] of wrappers) {
	test(`${name}: async options are used and rendered`, async () => {
		useFake();
		const { input, output, c, pr } = run(fn, { debounceMs: 100 });
		await flush();
		must(c.calls.length >= 1, `${name} with an async options function: the function was never called`);
		const mark = output.buffer.length;
		c.calls[0].d.resolve([{ value: 'zebra', label: 'Zebra-Result' }, { value: 'yak', label: 'Yak-Result' }]);
		await tick(50);
		must(output.text(mark).includes('Zebra-Result'), `${name}: after the async options resolved, the rendered prompt should list "Zebra-Result" (no keypress needed); rendered: ${JSON.stringify(output.text(mark).slice(0, 200))}`);
		esc(input);
		await pr;
	});

	test(`${name}: minSearchLength shows "Type at least N characters"`, async () => {
		useFake();
		const { input, output, c, pr } = run(fn, { debounceMs: 100, minSearchLength: 3 });
		await flush();
		c.calls[0].d.resolve(opts('', 'A'));
		await flush();
		const mark = output.buffer.length;
		typeText(input, 'ab');
		await tick(500);
		must(c.callsFor('ab').length === 0 && c.callsFor('a').length === 0, `${name} minSearchLength 3: input "ab" must not call the options function`);
		must(/Type at least 3 characters/.test(output.text(mark)), `${name} minSearchLength 3, input "ab": the prompt should show "Type at least 3 characters"; rendered: ${JSON.stringify(output.text(mark).slice(-200))}`);
		esc(input);
		await pr;
	});

	test(`${name}: loadingMessage override is shown while loading`, async () => {
		useFake();
		const { input, output, c, pr } = run(fn, { debounceMs: 100, loadingMessage: 'Fetching-from-guard-probe' });
		await flush();
		c.calls[0].d.resolve(opts('', 'A'));
		await flush();
		const mark = output.buffer.length;
		typeText(input, 'q');
		await tick(300);
		must(c.callsFor('q').length === 1, 'typing "q" did not start a fetch');
		await tick(300);
		must(output.text(mark).includes('Fetching-from-guard-probe'), `${name} loadingMessage: while fetching "q" the prompt should show the custom loadingMessage "Fetching-from-guard-probe"; rendered: ${JSON.stringify(output.text(mark).slice(-200))}`);
		esc(input);
		await pr;
	});

	test(`${name}: noResultsMessage override is shown when a search returns nothing`, async () => {
		useFake();
		const { input, output, c, pr } = run(fn, { debounceMs: 100, noResultsMessage: 'Nothing-here-guard-probe' });
		await flush();
		c.calls[0].d.resolve(opts('', 'A'));
		await flush();
		const mark = output.buffer.length;
		typeText(input, 'q');
		await tick(300);
		c.callsFor('q')[0].d.resolve([]);
		await tick(100);
		const t = output.text(mark);
		must(t.includes('Nothing-here-guard-probe'), `${name} noResultsMessage: with an empty result for "q" the prompt should show the custom message "Nothing-here-guard-probe"; rendered: ${JSON.stringify(t.slice(-200))}`);
		esc(input);
		await pr;
	});

	test(`${name}: debounceMs, cacheResults, retries and fallbackOptions reach the core prompt`, async () => {
		useFake();
		const F = [{ value: 'fb1', label: 'Fallback-One' }];
		const { input, output, c, pr } = run(fn, { debounceMs: 1000, cacheResults: true, maxCacheSize: 5, maxRetries: 1, retryDelay: 200, fallbackOptions: F });
		await flush();
		c.calls[0].d.resolve(opts('', 'A'));
		await flush();
		typeText(input, 'q');
		await tick(600);
		must(c.callsFor('q').length === 0, `${name} debounceMs 1000: "q" must not be fetched 600 ms after typing; fetched ${c.callsFor('q').length} times`);
		await tick(500);
		must(c.callsFor('q').length === 1, `${name} debounceMs 1000: "q" should be fetched 1000 ms after typing; fetched ${c.callsFor('q').length} times`);
		c.callsFor('q')[0].d.resolve(opts('q', 'Q'));
		await flush();
		input.emit('keypress', '', { name: 'backspace' });
		await tick(1500);
		typeText(input, 'q');
		await tick(1500);
		must(c.callsFor('q').length === 1, `${name} cacheResults: revisiting "q" must not refetch; fetched ${c.callsFor('q').length} times`);
		typeText(input, 'z');
		await tick(1100);
		must(c.callsFor('qz').length === 1, `${name}: typing "qz" did not fetch`);
		c.callsFor('qz')[0].d.reject(new Error('fail'));
		await tick(400);
		must(c.callsFor('qz').length === 2, `${name} maxRetries 1 / retryDelay 200: a failed fetch should be retried once; "qz" fetched ${c.callsFor('qz').length} times`);
		const mark = output.buffer.length;
		c.callsFor('qz')[1].d.reject(new Error('fail'));
		await tick(100);
		must(output.text(mark).includes('Fallback-One'), `${name} fallbackOptions: after retries are exhausted the fallback option "Fallback-One" should be rendered; rendered: ${JSON.stringify(output.text(mark).slice(-200))}`);
		esc(input);
		await pr;
	});
}
