import { guard, mkWindow, mk, rect, collect, entryFor, close, fmt } from './zz_guard_h.js';
guard('R10a', async (report) => {
	const window = mkWindow(200, 100);
	const cases: [string, any, boolean, number][] = [
		['fully inside viewport 200x100', rect(10, 10, 50, 50), true, 1],
		['partially visible (50x50 of 100x100)', rect(150, 50, 100, 100), true, 0.25],
		['half visible on the left', rect(-25, 10, 50, 40), true, 0.5],
		['completely outside viewport', rect(300, 300, 50, 50), false, 0]
	];
	const targets = cases.map((c) => mk(window, c[1]));
	const { batches } = await collect(window, targets);
	cases.forEach((c, i) => {
		const e = entryFor(batches, targets[i]);
		if (!e) { report(`no entry delivered for target "${c[0]}"`); return; }
		if (e.isIntersecting !== c[2] || !close(e.intersectionRatio, c[3])) report(`viewport root (window.innerWidth=200, innerHeight=100), target ${c[0]} at ${JSON.stringify([c[1].left, c[1].top, c[1].width, c[1].height])}: expected isIntersecting=${c[2]} ratio=${c[3]}, got ${fmt(e)}`);
	});
	const e1 = entryFor(batches, targets[1]);
	if (e1 && e1.intersectionRect && !(close(e1.intersectionRect.left, 150) && close(e1.intersectionRect.top, 50) && close(e1.intersectionRect.width, 50) && close(e1.intersectionRect.height, 50))) {
		report(`intersectionRect of partially visible target should be left=150 top=50 width=50 height=50, got ${JSON.stringify(e1.intersectionRect)}`);
	}
});
