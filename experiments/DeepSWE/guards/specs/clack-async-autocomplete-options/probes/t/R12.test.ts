// R12 (+R13): a rejection whose name is 'AbortError' is silently ignored (loading false, no loadError, nothing
// retried); any other failure sets loadError to a string (and ends loading).
import { afterEach, test, vi } from 'vitest';
import { controlled, flush, mk, must, opts, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

function abortErr(kind: string) {
	if (kind === 'DOMException') return new DOMException('The operation was aborted', 'AbortError');
	const e = new Error('aborted');
	e.name = 'AbortError';
	return e;
}

for (const kind of ['DOMException', 'Error named AbortError']) {
	test(`initial fetch rejects with ${kind}`, async () => {
		useFake();
		const c = controlled();
		const { p } = mk({ options: c.fn, maxRetries: 2, retryDelay: 100 });
		p.prompt();
		await flush();
		must(c.calls.length >= 1, 'async options: the resolver was never called');
		c.calls[0].d.reject(abortErr(kind));
		await tick(3000);
		must(p.loading === false, `initial fetch rejected with ${kind} (name 'AbortError'): loading should be set to false; got ${p.loading}`);
		must(!p.loadError, `initial fetch rejected with ${kind} (name 'AbortError'): must be silently ignored, loadError must not be set; got ${JSON.stringify(p.loadError)}`);
		must(c.calls.length === 1, `initial fetch rejected with ${kind} (name 'AbortError'), maxRetries 2: an AbortError must not be retried; resolver called ${c.calls.length} times`);
	});
	test(`typed fetch rejects with ${kind}`, async () => {
		useFake();
		const c = controlled();
		const { input, p } = mk({ options: c.fn, maxRetries: 2, retryDelay: 100, debounceMs: 100 });
		p.prompt();
		await flush();
		c.calls[0].d.resolve(opts(''));
		await flush();
		typeText(input, 'q');
		await tick(500);
		const cq = c.callsFor('q')[0];
		must(cq, 'typing "q" did not start a fetch');
		cq.d.reject(abortErr(kind));
		await tick(3000);
		must(p.loading === false, `"q" fetch rejected with ${kind} (name 'AbortError'): loading should be set to false; got ${p.loading}`);
		must(!p.loadError, `"q" fetch rejected with ${kind} (name 'AbortError'): loadError must not be set; got ${JSON.stringify(p.loadError)}`);
		must(c.callsFor('q').length === 1, `"q" fetch rejected with ${kind} (name 'AbortError'), maxRetries 2: must not be retried; called ${c.callsFor('q').length} times`);
	});
}

test('initial fetch failure sets loadError to a string', async () => {
	useFake();
	const c = controlled();
	const { p } = mk({ options: c.fn });
	p.prompt();
	await flush();
	must(c.calls.length >= 1, 'async options: the resolver was never called');
	c.calls[0].d.reject(new Error('boom'));
	await tick(10);
	must(typeof p.loadError === 'string' && p.loadError.length > 0, `initial fetch rejected with Error('boom'): loadError should be set to a (non-empty) string; got ${JSON.stringify(p.loadError)} (${typeof p.loadError})`);
	must(!p.loading, `initial fetch failed (no retries): loading should be false; got ${p.loading}`);
});

const reasons: [string, any][] = [
	["Error('boom')", new Error('boom')],
	["TypeError('bad')", new TypeError('bad')],
	["the string 'plain failure'", 'plain failure'],
	['a plain object {code: 42}', { code: 42 }],
];
for (const [name, reason] of reasons) {
	test(`typed fetch rejected with ${name}`, async () => {
		useFake();
		const c = controlled();
		const { input, p } = mk({ options: c.fn, debounceMs: 100 });
		p.prompt();
		await flush();
		c.calls[0].d.resolve(opts(''));
		await flush();
		typeText(input, 'q');
		await tick(500);
		const cq = c.callsFor('q')[0];
		must(cq, 'typing "q" did not start a fetch');
		cq.d.reject(reason);
		await tick(10);
		must(typeof p.loadError === 'string' && p.loadError.length > 0, `"q" fetch rejected with ${name}: loadError should be set to a (non-empty) string; got ${JSON.stringify(p.loadError)} (${typeof p.loadError})`);
		must(!p.loading, `"q" fetch failed (no retries): loading should be false; got ${p.loading}`);
	});
}
