// R4 (+R5): the detection call is also the first fetch (its result is applied, no second call without input);
// the resolver receives (search, { signal: AbortSignal }).
import { afterEach, test, vi } from 'vitest';
import { controlled, deferred, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

test('detection call result is applied and no second fetch happens without input', async () => {
	useFake();
	let n = 0;
	const ds: ReturnType<typeof deferred<any[]>>[] = [];
	const fn = async () => {
		n++;
		const d = deferred<any[]>();
		ds.push(d);
		return d.promise;
	};
	let m: any;
	try {
		m = mk({ options: fn });
	} catch (e: any) {
		must(false, `async options: the AutocompletePrompt constructor threw: ${e?.message ?? e}`);
	}
	const { p } = m;
	p.prompt();
	await flush();
	must(ds.length >= 1, 'async options: the options function was never invoked after construction + prompt()');
	ds[0].resolve(opts('', 'call1'));
	await tick(2000);
	must(n === 1, `async options: the detection call must serve as the first fetch; without any input the function should have been called exactly once, but it was called ${n} times`);
	must(same(p.filteredOptions, opts('', 'call1')), `async options: filteredOptions should be the result of the detection call (call #1); got ${show(p.filteredOptions)}`);
});

test('resolver arguments on the initial and on a typed fetch', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn });
	p.prompt();
	await flush();
	const c0 = c.calls[0];
	must(c0, 'async options: the resolver was never called');
	must(c0.search === '', `initial fetch: first argument (search) should be "" (empty input); got ${JSON.stringify(c0.search)}`);
	must(c0.signal instanceof AbortSignal, `initial fetch: second argument should be an object containing signal (an AbortSignal); got ${c0.ctx && typeof c0.ctx === 'object' ? 'object with keys ' + JSON.stringify(Object.keys(c0.ctx)) : typeof c0.ctx}`);
	must(c0.abortedAtCall === false, 'initial fetch: the signal passed to the resolver was already aborted');
	c0.d.resolve(opts(''));
	await flush();
	typeText(input, 'ab');
	await tick(1000);
	const c1 = c.calls.find((x) => x.search === 'ab');
	must(c1, `typed fetch: the resolver should be called with search "ab"; searches seen: ${JSON.stringify(c.calls.map((x) => x.search))}`);
	must(c1!.signal instanceof AbortSignal, 'typed fetch: second argument should be an object containing signal (an AbortSignal)');
	must(c1!.abortedAtCall === false, 'typed fetch: the signal passed to the resolver was already aborted');
});
