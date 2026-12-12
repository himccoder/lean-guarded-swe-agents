import { guard, mkWindow, mk, rect, wait, collect, entryFor, flat, close } from './zz_guard_h.js';
guard('R3', async (report) => {
	const window = mkWindow();
	const a = mk(window, rect(10, 10, 20, 20));
	const b = mk(window, rect(500, 500, 20, 20));
	const { batches, observer } = await collect(window, [a, b]);
	const all = flat(batches);
	for (const [n, t] of [['inside target', a], ['outside (non-intersecting) target', b]] as any) {
		const c = all.filter((e: any) => e.target === t).length;
		if (c !== 1) report(`expected exactly 1 initial entry for the ${n} after observe(), got ${c}`);
	}
	for (const e of all) if (!(e instanceof (window as any).IntersectionObserverEntry) || e.time === undefined || typeof e.time !== 'number') report('delivered entries should be IntersectionObserverEntry instances with a numeric time');
	// repeated observe of the same target is not a "newly observed" target
	const window2 = mkWindow();
	const c1 = mk(window2, rect(1, 1, 5, 5));
	const batches2: any[][] = [];
	const o2 = new window2.IntersectionObserver((e: any[]) => batches2.push(e));
	o2.observe(c1); o2.observe(c1);
	await wait();
	const n2 = batches2.flat().filter((e: any) => e.target === c1).length;
	if (n2 !== 1) report(`observe(sameTarget) called twice should queue 1 initial entry, got ${n2}`);
	// takeRecords (R1)
	const window3 = mkWindow();
	const d = mk(window3, rect(1, 1, 5, 5));
	const e2 = mk(window3, rect(300, 1, 5, 5));
	let cb = 0;
	const o3 = new window3.IntersectionObserver(() => { cb++; });
	o3.observe(d); o3.observe(e2);
	const rec = o3.takeRecords();
	if (!Array.isArray(rec) || rec.length !== 2 || rec[0].target !== d || rec[1].target !== e2) {
		report(`takeRecords() right after observe(d); observe(e) should return 2 entries [d, e] in order, got ${Array.isArray(rec) ? rec.length + ' entries' : typeof rec}`);
	}
	if (o3.takeRecords().length !== 0) report('second takeRecords() should return [] (queue is emptied by the first call)');
	await wait();
	if (cb !== 0) report('entries already taken with takeRecords() must not be delivered to the callback again; callback was invoked ' + cb + ' time(s)');
});
