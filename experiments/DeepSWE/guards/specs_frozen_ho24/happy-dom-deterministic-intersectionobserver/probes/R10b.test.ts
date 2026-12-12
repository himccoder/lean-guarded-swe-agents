import { guard, mkWindow, mk, rect, collect, entryFor, close, fmt } from './zz_guard_h.js';
guard('R10b', async (report) => {
	const window = mkWindow(1000, 1000);
	const root = mk(window, rect(100, 100, 200, 100));
	const cases: [string, any, boolean, number][] = [
		['fully inside root', rect(120, 120, 50, 50), true, 1],
		['half inside root (right edge)', rect(250, 120, 100, 50), true, 0.5],
		['outside root but inside viewport', rect(500, 500, 50, 50), false, 0],
		['above root', rect(120, 20, 50, 50), false, 0]
	];
	const targets = cases.map((c) => mk(window, c[1], root));
	const { batches, observer } = await collect(window, targets, { root });
	if (observer.root !== root) report('observer.root should be the root element passed in options');
	cases.forEach((c, i) => {
		const e = entryFor(batches, targets[i]);
		if (!e) { report(`no entry delivered for target "${c[0]}"`); return; }
		if (e.isIntersecting !== c[2] || !close(e.intersectionRatio, c[3])) report(`element root at (100,100,200x100), target ${c[0]}: expected isIntersecting=${c[2]} ratio=${c[3]}, got ${fmt(e)}`);
	});
	const o2 = new window.IntersectionObserver(() => {});
	if (o2.root !== null) report('observer.root should be null when no root option is given (viewport), got ' + String(o2.root));
	const o3 = new window.IntersectionObserver(() => {}, { root: null });
	if (o3.root !== null) report('root: null should be accepted and observer.root should be null');
});
