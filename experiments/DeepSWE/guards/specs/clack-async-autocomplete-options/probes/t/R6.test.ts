// R6 (+R7, R8): loading is true while a fetch is in flight (also the first fetch, right after construction) and
// false once it completed; fetch completion re-renders only when the prompt is active: nothing is written before
// prompt(), and once active the new results are rendered without a keypress.
import { afterEach, test, vi } from 'vitest';
import { controlled, flush, mk, must, opts, same, show, tick, typeText, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

test('loading during and after the initial and a typed fetch', async () => {
	useFake();
	const c = controlled();
	const { input, p } = mk({ options: c.fn });
	await flush();
	if (c.calls.length > 0) {
		must(p.loading === true, `the first fetch was started at construction and is still pending: loading should be true (before prompt()); got ${p.loading}`);
	}
	p.prompt();
	await flush();
	must(c.calls.length >= 1, 'async options: the resolver was never called');
	must(p.loading === true, `initial fetch pending: loading should be true; got ${p.loading}`);
	c.calls[0].d.resolve(opts(''));
	await tick(5);
	must(!p.loading, `initial fetch resolved (no loadingMinDuration): loading should be false; got ${p.loading}`);
	must(same(p.filteredOptions, opts('')), `initial fetch resolved: its result should be applied right away when loadingMinDuration is not set; got ${show(p.filteredOptions)}`);
	typeText(input, 'q');
	await tick(1000);
	const cq = c.callsFor('q')[0];
	must(cq, 'typing "q" did not trigger a fetch within 1 s');
	must(p.loading === true, `typed fetch "q" pending: loading should be true; got ${p.loading}`);
	cq.d.resolve(opts('q'));
	await tick(5);
	must(!p.loading, `typed fetch "q" resolved: loading should be false; got ${p.loading}`);
});

test('fetch completing before prompt() does not render; its result is shown once the prompt starts', async () => {
	useFake();
	let m: any;
	try {
		m = mk({ options: async () => opts('', 'early') });
	} catch (e: any) {
		must(false, `constructing AutocompletePrompt with async options threw: ${e?.message ?? e}`);
	}
	const { output: out, p } = m;
	await tick(2000);
	must(out.buffer.length === 0, `a fetch that completed before prompt() was called must not render (no re-render during construction); output got ${out.buffer.length} writes: ${JSON.stringify(out.text()).slice(0, 120)}`);
	must(p.state === 'initial', `a fetch that completed before prompt() must not change state; state should still be "initial"; got ${p.state}`);
	p.prompt();
	await flush();
	must(out.text().includes('~early1'), `after prompt(), the frame should show the options fetched earlier; output: ${JSON.stringify(out.text()).slice(0, 160)}`);
});

test('completion of the initial and of a typed fetch re-renders the active prompt without a keypress', async () => {
	useFake();
	const c = controlled();
	const { input, output, p } = mk({ options: c.fn });
	p.prompt();
	await flush();
	let mark = output.buffer.length;
	c.calls[0].d.resolve(opts('', 'first'));
	await flush();
	must(output.text(mark).includes('~first1'), `initial fetch resolved while the prompt is active: expected a re-render showing the results; new output: ${JSON.stringify(output.text(mark)).slice(0, 160)}`);
	typeText(input, 'w');
	await tick(1000);
	const cw = c.callsFor('w')[0];
	must(cw, 'typing "w" did not trigger a fetch');
	mark = output.buffer.length;
	cw.d.resolve(opts('w', 'second'));
	await flush();
	must(output.text(mark).includes('w~second1'), `typed fetch resolved while the prompt is active: expected a re-render showing the results; new output: ${JSON.stringify(output.text(mark)).slice(0, 160)}`);
});
