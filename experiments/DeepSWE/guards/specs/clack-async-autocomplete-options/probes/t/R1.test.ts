// R1: the existing option forms (static array, synchronous function) keep their current behavior:
// options available synchronously at construction, synchronous filtering on every keystroke, sync functions are
// called with this = the prompt (path() relies on this.userInput), no loading state.
import { afterEach, test, vi } from 'vitest';
import { enter, mk, must, show, tick, typeText, useFake, vals } from './h.ts';

const fruits = [
	{ value: 'apple', label: 'Apple' },
	{ value: 'banana', label: 'Banana' },
	{ value: 'cherry', label: 'Cherry' },
	{ value: 'grape', label: 'Grape' },
	{ value: 'orange', label: 'Orange' },
];
afterEach(() => vi.useRealTimers());

test('static array: options available synchronously at construction', () => {
	const { p } = mk({ options: fruits });
	must(show(p.filteredOptions) === show(fruits), `static options array: filteredOptions right after construction should be all 5 options; got ${show(p.filteredOptions)}`);
	must(p.selectedValues.length === 1 && p.selectedValues[0] === 'apple', `static options array: first option should be preselected (non-multiple), as before; got ${JSON.stringify(p.selectedValues)}`);
	must(p.loading !== true, `static options array: loading must not be true (nothing is fetched); got ${p.loading}`);
});

test('static array: typing filters synchronously and nothing changes later', async () => {
	useFake();
	const { input, p } = mk({ options: fruits });
	p.prompt();
	typeText(input, 'ap');
	must(JSON.stringify(vals(p.filteredOptions)) === '["apple","grape"]', `static options array: typing "ap" should synchronously (same tick, no debounce) filter to apple,grape; got ${show(p.filteredOptions)}`);
	await tick(2000);
	must(JSON.stringify(vals(p.filteredOptions)) === '["apple","grape"]', `static options array: filteredOptions changed 2 s after typing "ap" (no async work expected); got ${show(p.filteredOptions)}`);
	must(p.loading !== true, `static options array: loading must not be true; got ${p.loading}`);
	typeText(input, 'z');
	must(p.filteredOptions.length === 0, `static options array: typing "apz" should synchronously give no matches; got ${show(p.filteredOptions)}`);
});

test('static array: typing + Enter resolves the match', async () => {
	useFake();
	const { input, p } = mk({ options: fruits });
	const pr = p.prompt();
	typeText(input, 'gr');
	enter(input);
	const v = await pr;
	must(v === 'grape', `static options array: typing "gr" + Enter should resolve "grape"; got ${String(v)}`);
});

test('sync function: called with this = prompt, re-evaluated and filtered synchronously on input', async () => {
	useFake();
	const thisSeen: any[] = [];
	const X = [{ value: 'x1', label: 'xa' }, { value: 'x2', label: 'xb' }, { value: 'z', label: 'zz' }];
	const Y = [{ value: 'y1', label: 'ya' }, { value: 'y2', label: 'yb' }];
	const fn = function (this: any) {
		thisSeen.push(this);
		return String(this?.userInput ?? '').startsWith('x') ? X : Y;
	};
	let m: any;
	try {
		m = mk({ options: fn });
	} catch (e: any) {
		must(false, `sync options function using this.userInput (like path()) made the AutocompletePrompt constructor throw: ${e?.message ?? e}`);
	}
	const { input, p } = m;
	must(JSON.stringify(vals(p.filteredOptions)) === '["y1","y2"]', `sync options function: filteredOptions right after construction should be the function's result (y1,y2); got ${show(p.filteredOptions)}`);
	must(thisSeen.length > 0 && thisSeen.every((t) => t === p), 'sync options function: it must be called with this = the AutocompletePrompt instance, as before (path() relies on this.userInput)');
	const pr = p.prompt();
	typeText(input, 'x');
	must(JSON.stringify(vals(p.filteredOptions)) === '["x1","x2"]', `sync options function: typing "x" should synchronously re-evaluate the function and filter its result to x1,x2; got ${show(p.filteredOptions)}`);
	must(thisSeen.every((t) => t === p), 'sync options function: every call must have this = the AutocompletePrompt instance');
	await tick(2000);
	must(JSON.stringify(vals(p.filteredOptions)) === '["x1","x2"]', `sync options function: filteredOptions changed 2 s after typing; got ${show(p.filteredOptions)}`);
	must(p.loading !== true, `sync options function: loading must not be true; got ${p.loading}`);
	enter(input);
	const v = await pr;
	must(v === 'x1', `sync options function: typing "x" + Enter should resolve "x1"; got ${String(v)}`);
});

test('sync function with two declared parameters is still synchronous', async () => {
	useFake();
	const fn = (_search?: any, _ctx?: any) => [
		{ value: 'apple', label: 'Apple' },
		{ value: 'grape', label: 'Grape' },
		{ value: 'kiwi', label: 'Kiwi' },
	];
	const { input, p } = mk({ options: fn });
	must(JSON.stringify(vals(p.filteredOptions)) === '["apple","grape","kiwi"]', `sync options function declaring 2 parameters: options should be available synchronously at construction; got ${show(p.filteredOptions)}`);
	p.prompt();
	typeText(input, 'ap');
	must(JSON.stringify(vals(p.filteredOptions)) === '["apple","grape"]', `sync options function declaring 2 parameters: typing "ap" should synchronously filter to apple,grape; got ${show(p.filteredOptions)}`);
	must(p.loading !== true, `sync options function declaring 2 parameters: loading must not be true; got ${p.loading}`);
});
