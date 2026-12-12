import { guard, mkWindow, mk, rect, collect, entryFor, fmt } from './zz_guard_h.js';
guard('R10d', async (report) => {
	const window = mkWindow(200, 100);
	const inside = mk(window, rect(50, 50, 0, 0));
	const line = mk(window, rect(10, 10, 50, 0));
	const outside = mk(window, rect(500, 500, 0, 0));
	const margin = mk(window, rect(205, 50, 0, 0));
	const { batches } = await collect(window, [inside, line, outside]);
	const chk = (name: string, t: any, ii: boolean, ratio: number, batchesX = batches) => {
		const e = entryFor(batchesX, t);
		if (!e) { report(`no entry for zero-area target ${name}`); return; }
		if (e.isIntersecting !== ii || e.intersectionRatio !== ratio) report(`zero-area target ${name} in viewport 200x100: expected isIntersecting=${ii} intersectionRatio=${ratio}, got ${fmt(e)}`);
	};
	chk('0x0 inside', inside, true, 1);
	chk('50x0 line inside', line, true, 1);
	chk('0x0 outside', outside, false, 0);
	const r2 = await collect(window, [margin], { rootMargin: '10px' });
	chk('0x0 at (205,50) with rootMargin 10px (contained by grown root)', margin, true, 1, r2.batches);
	const r3 = await collect(window, [margin], {});
	chk('0x0 at (205,50) without margin', margin, false, 0, r3.batches);
	// element root
	const w2 = mkWindow(1000, 1000);
	const root = mk(w2, rect(100, 100, 200, 100));
	const zi = mk(w2, rect(150, 150, 0, 0), root);
	const zo = mk(w2, rect(600, 600, 0, 0), root);
	const r4 = await collect(w2, [zi, zo], { root });
	chk('0x0 inside element root', zi, true, 1, r4.batches);
	chk('0x0 outside element root', zo, false, 0, r4.batches);
});
