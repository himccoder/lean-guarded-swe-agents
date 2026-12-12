// R30: fallbackOptions are shown in filteredOptions once all retries are exhausted and loadError is set.
import { afterEach, test, vi } from 'vitest';
import { controlled, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

const F = [{ value: 'fb1', label: 'fb1' }, { value: 'fb2', label: 'fb2' }];

test('fallback after exhausted retries (initial fetch)', async () => {
	useFake();
	const c = controlled();
	const { p } = mk({ options: c.fn, maxRetries: 1, retryDelay: 500, fallbackOptions: F });
	p.prompt();
	await flush();
	c.calls[0].d.reject(new Error('fail'));
	await tick(100);
	must(!same(p.filteredOptions, F), `fallbackOptions must not be shown while a retry is still pending; got ${show(p.filteredOptions)}`);
	await tick(500);
	must(c.calls.length === 2, `retry did not start; calls ${c.calls.length}`);
	c.calls[1].d.reject(new Error('fail'));
	await tick(10);
	must(typeof p.loadError === 'string' && p.loadError.length > 0, `retries exhausted: loadError should be set; got ${JSON.stringify(p.loadError)}`);
	must(same(p.filteredOptions, F), `retries exhausted with fallbackOptions: filteredOptions should be the fallback options; got ${show(p.filteredOptions)}`);
});

test('fallback after a failed typed fetch (no retries)', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn, debounceMs: 100, fallbackOptions: F });
	p.prompt();
	await flush();
	c.calls[0].d.resolve(opts('fb', 'ok'));
	await flush();
	typeText(input, 'fb');
	await tick(500);
	const cfb = c.callsFor('fb')[0];
	must(cfb, 'typing "fb" did not fetch');
	cfb.d.reject(new Error('fail'));
	await tick(10);
	must(typeof p.loadError === 'string' && p.loadError.length > 0, `typed fetch failed: loadError should be set; got ${JSON.stringify(p.loadError)}`);
	must(same(p.filteredOptions, F), `typed fetch failed with fallbackOptions: filteredOptions should be the fallback options; got ${show(p.filteredOptions)}`);
});

test('without fallbackOptions filteredOptions remains empty on failure', async () => {
	useFake();
	const c = controlled();
	const { p } = mk({ options: c.fn, maxRetries: 1, retryDelay: 100 });
	p.prompt();
	await flush();
	c.calls[0].d.reject(new Error('fail'));
	await tick(200);
	c.calls[1].d.reject(new Error('fail'));
	await tick(10);
	must(typeof p.loadError === 'string' && p.loadError.length > 0, `retries exhausted: loadError should be set; got ${JSON.stringify(p.loadError)}`);
	must(Array.isArray(p.filteredOptions) && p.filteredOptions.length === 0, `no fallbackOptions given: filteredOptions should remain empty after the failure; got ${show(p.filteredOptions)}`);
});
