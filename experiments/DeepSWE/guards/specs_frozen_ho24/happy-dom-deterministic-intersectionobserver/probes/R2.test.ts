import { guard, mkWindow, mk, rect, wait } from './zz_guard_h.js';
guard('R2', async (report) => {
	const window = mkWindow();
	const t = mk(window, rect(10, 10, 20, 20));
	let calls = 0;
	const o = new window.IntersectionObserver(() => { calls++; });
	o.observe(t);
	if (calls !== 0) report('observe() invoked the callback synchronously (callback calls right after observe(): ' + calls + ', expected 0)');
	await Promise.resolve();
	await wait();
	if (calls < 1) report('callback was never invoked asynchronously after observe() of an element (expected 1 call with initial entry, got ' + calls + ')');
	const w2 = mkWindow();
	const t2 = mk(w2, rect(500, 500, 20, 20)); // non-intersecting too
	let calls2 = 0;
	const o2 = new w2.IntersectionObserver(() => { calls2++; });
	o2.observe(t2);
	if (calls2 !== 0) report('observe() of a non-intersecting target invoked the callback synchronously');
	await wait();
});
