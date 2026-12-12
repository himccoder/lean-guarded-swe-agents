// R3 (+R2): async options are detected by invoking the function and checking for a thenable result, whatever the
// declared arity or kind of function; their resolved results become filteredOptions (initial and typed searches).
import { afterEach, test, vi } from 'vitest';
import { controlled, deferred, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

async function check(name: string, make: (d: ReturnType<typeof deferred<any[]>>) => any) {
	useFake();
	const d = deferred<any[]>();
	let m: any;
	try {
		m = mk({ options: make(d) });
	} catch (e: any) {
		must(false, `${name} as options: the AutocompletePrompt constructor threw: ${e?.message ?? e}`);
	}
	const { p } = m;
	p.prompt();
	await flush();
	must(p.loading === true, `${name} as options: should be detected as async (loading true while its result is pending); loading=${p.loading}`);
	const tag = name.replace(/\W/g, '');
	d.resolve(opts('', tag));
	await flush();
	must(same(p.filteredOptions, opts('', tag)), `${name} as options: its resolved result should become filteredOptions; got ${show(p.filteredOptions)}`);
	must(!p.loading, `${name} as options: loading should be false after the result arrived; got ${p.loading}`);
}

test('zero-parameter async arrow function', async () => {
	await check('zero-parameter async () => ...', (d) => async () => d.promise);
});
test('plain (non-async) function returning a Promise', async () => {
	await check('plain function returning a Promise', (d) => function () {
		return d.promise;
	});
});
test('function returning a custom thenable (not a Promise)', async () => {
	await check('function returning a custom thenable', (d) => () => ({ then: (ok: any, err: any) => d.promise.then(ok, err) }));
});
test('two-parameter async function', async () => {
	await check('async (search, opts) => ...', (d) => async (_s: string, _o: any) => d.promise);
});

test('async options: initial results and typed-search results are applied', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn });
	p.prompt();
	await flush();
	must(c.calls.length >= 1, 'async options: the resolver was never called after construction + prompt()');
	c.calls[0].d.resolve(opts('', 'init'));
	await flush();
	must(same(p.filteredOptions, opts('', 'init')), `async options: after the initial fetch resolved, filteredOptions should be its result; got ${show(p.filteredOptions)}`);
	typeText(input, 'ab');
	await tick(1000);
	const call = c.calls.find((x) => x.search === 'ab');
	must(call, `async options: typing "ab" and waiting 1 s should call the resolver with search "ab"; searches seen: ${JSON.stringify(c.calls.map((x) => x.search))}`);
	call!.d.resolve(opts('ab', 't'));
	await flush();
	must(same(p.filteredOptions, opts('ab', 't')), `async options: after the "ab" fetch resolved, filteredOptions should be its result; got ${show(p.filteredOptions)}`);
});
