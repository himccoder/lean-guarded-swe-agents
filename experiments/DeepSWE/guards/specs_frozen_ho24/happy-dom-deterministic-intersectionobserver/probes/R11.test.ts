import { guard, mkWindow, mk, rect, wait, entryFor } from './zz_guard_h.js';
guard('R11', async (report) => {
	const window = mkWindow();
	const a = mk(window, rect(10, 10, 20, 20));
	const b = mk(window, rect(40, 10, 20, 20));
	const c = mk(window, rect(70, 10, 20, 20));
	const batches: any[][] = [];
	const o = new window.IntersectionObserver((e: any[]) => batches.push([...e]));
	// unobserving something never observed must not throw
	try { o.unobserve(a); } catch (e: any) { report('unobserve() of a target that is not observed must not throw, threw: ' + e.message); }
	o.observe(a); o.observe(b);
	await wait();
	const first = batches.flat().map((e: any) => e.target);
	if (!first.includes(a) || !first.includes(b)) report('initial entries for observed a and b were not both delivered');
	const n = batches.length;
	o.unobserve(a);
	o.observe(c);
	await wait();
	const later = batches.slice(n).flat().map((e: any) => e.target);
	if (later.includes(a)) report('after unobserve(a), later deliveries must not contain entries for a');
	if (!later.includes(c)) report('after unobserve(a) then observe(c), entry for c should still be delivered');
	if (later.includes(b)) report('b was already delivered and unchanged; it must not be delivered again after observe(c)');
	// pending entries of an unobserved target must not make the target observable again: re-observe queues a fresh initial entry
	const b2: any[][] = [];
	const o2 = new window.IntersectionObserver((e: any[]) => b2.push([...e]));
	o2.observe(a); await wait(); o2.unobserve(a); o2.observe(a); await wait();
	if (b2.flat().filter((e: any) => e.target === a).length !== 2) report('unobserve(a) followed by observe(a) is a newly observed target and should deliver a new initial entry (expected 2 entries for a in total)');
});
