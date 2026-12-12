// R28: on submit / cancel: abort in-flight fetches, clear debounce / min-duration / retry timers, reset the
// transient async state (loading, loadError, searchTooShort, retryCount).
import { afterEach, test, vi } from 'vitest';
import { controlled, enter, esc, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

for (const [how, act] of [['cancel (Escape)', esc], ['submit (Enter)', enter]] as const) {
	test(`${how}: in-flight fetch is aborted and loading reset`, async () => {
		useFake();
		const c = controlled();
		const { input, p } = mk({ options: c.fn, debounceMs: 100 });
		const pr = p.prompt();
		await flush();
		c.calls[0].d.resolve(opts('', 'A'));
		await flush();
		typeText(input, 'q');
		await tick(300);
		const cq = c.callsFor('q')[0];
		must(cq, 'typing "q" did not start a fetch');
		must(p.loading === true, `fetch "q" in flight: loading should be true; got ${p.loading}`);
		act(input);
		await pr;
		await tick(10);
		must(cq.signal?.aborted === true, `${how} with fetch "q" in flight: its AbortSignal should be aborted; aborted=${cq.signal?.aborted}`);
		must(p.loading === false, `${how}: loading should be reset to false; got ${p.loading}`);
		const before = show(p.filteredOptions);
		cq.d.resolve(opts('q', 'LATE'));
		await tick(500);
		must(show(p.filteredOptions) === before && p.loading === false, `${how}: the late result of the aborted fetch must not change state; filteredOptions ${before} -> ${show(p.filteredOptions)}, loading ${p.loading}`);
	});

	test(`${how}: pending debounce and pending retry timers are cleared`, async () => {
		useFake();
		const c = controlled();
		const { input, p } = mk({ options: c.fn, debounceMs: 500, maxRetries: 2, retryDelay: 1000 });
		const pr = p.prompt();
		await flush();
		c.calls[0].d.reject(new Error('fail'));
		await tick(100);
		must(p.loading === true, `a retry is pending: loading should be true; got ${p.loading}`);
		act(input);
		await pr;
		await tick(5000);
		must(c.calls.length === 1, `${how} while a retry was pending: no retry may start afterwards; resolver was called ${c.calls.length} times`);
		must(p.loading === false, `${how} while a retry was pending: loading should be false; got ${p.loading}`);
		must(!p.loadError, `${how}: loadError should be reset; got ${JSON.stringify(p.loadError)}`);
		must(!p.retryCount, `${how}: retryCount should be reset to 0; got ${JSON.stringify(p.retryCount)}`);

		const c2 = controlled();
		const m = mk({ options: c2.fn, debounceMs: 500 });
		const pr2 = m.p.prompt();
		await flush();
		c2.calls[0].d.resolve(opts('', 'A'));
		await flush();
		typeText(m.input, 'q');
		await tick(100);
		act(m.input);
		await pr2;
		await tick(5000);
		must(c2.calls.length === 1, `${how} while a debounce was pending (typed "q" 100 ms before): no fetch may start afterwards; resolver called ${c2.calls.length} times`);
	});

	test(`${how}: loadError, retryCount and searchTooShort are reset`, async () => {
		useFake();
		const c = controlled();
		const { p, input } = mk({ options: c.fn, maxRetries: 1, retryDelay: 100, minSearchLength: 3, debounceMs: 50 });
		const pr = p.prompt();
		await flush();
		c.calls[0].d.reject(new Error('fail'));
		await tick(200);
		c.calls[1].d.reject(new Error('fail'));
		await tick(10);
		must(typeof p.loadError === 'string' && p.loadError, `setup: loadError should be set after retries are exhausted; got ${JSON.stringify(p.loadError)}`);
		typeText(input, 'ab');
		await tick(100);
		must(p.searchTooShort === true, `setup: searchTooShort should be true for "ab" with minSearchLength 3; got ${p.searchTooShort}`);
		act(input);
		await pr;
		await tick(10);
		must(!p.loadError, `${how}: loadError should be reset (falsy); got ${JSON.stringify(p.loadError)}`);
		must(p.searchTooShort === false, `${how}: searchTooShort should be reset to false; got ${p.searchTooShort}`);
		must(!p.retryCount, `${how}: retryCount should be reset to 0; got ${JSON.stringify(p.retryCount)}`);
		must(p.loading === false, `${how}: loading should be false; got ${p.loading}`);
	});
}
