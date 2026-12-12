import { guard, mkWindow, mk, rect, collect, entryFor, close, fmt } from './zz_guard_h.js';
guard('R10c', async (report) => {
	// viewport root with px margins
	const window = mkWindow(200, 100);
	const out = mk(window, rect(205, 50, 20, 20)); // outside by 5px on right
	const big = mk(window, rect(0, 0, 100, 100));
	const r1 = await collect(window, [out], { rootMargin: '10px' });
	let e = entryFor(r1.batches, out);
	if (!e || !e.isIntersecting || !close(e.intersectionRatio, 0.25)) report(`viewport 200x100, rootMargin "10px", target (205,50,20x20): root grows to x<=210, expected isIntersecting=true ratio=0.25, got ${fmt(e)}`);
	const r0 = await collect(window, [out], {});
	e = entryFor(r0.batches, out);
	if (!e || e.isIntersecting !== false || e.intersectionRatio !== 0) report(`viewport 200x100, no rootMargin, target (205,50,20x20): expected isIntersecting=false ratio=0, got ${fmt(e)}`);
	const r2 = await collect(window, [big], { rootMargin: '-20px' });
	e = entryFor(r2.batches, big);
	if (!e || !close(e.intersectionRatio, 0.48)) report(`viewport 200x100, rootMargin "-20px", target (0,0,100x100): root shrinks to (20,20,160x60), expected ratio=0.48, got ${fmt(e)}`);
	const r3 = await collect(window, [big], { rootMargin: '0px 0px 0px -50px' }); // left -50: root x from 50
	e = entryFor(r3.batches, big);
	if (!e || !close(e.intersectionRatio, 0.5)) report(`viewport 200x100, rootMargin "0px 0px 0px -50px" (top right bottom left), target (0,0,100x100): expected ratio=0.5, got ${fmt(e)}`);
	// element root with margin
	const w2 = mkWindow(1000, 1000);
	const root = mk(w2, rect(100, 100, 200, 100));
	const t = mk(w2, rect(305, 120, 20, 20), root); // 5px right of root
	const r4 = await collect(w2, [t], { root, rootMargin: '10px 10px 10px 10px' });
	e = entryFor(r4.batches, t);
	if (!e || !e.isIntersecting || !close(e.intersectionRatio, 0.25)) report(`element root (100,100,200x100) with rootMargin "10px", target (305,120,20x20): expected isIntersecting=true ratio=0.25, got ${fmt(e)}`);
});
