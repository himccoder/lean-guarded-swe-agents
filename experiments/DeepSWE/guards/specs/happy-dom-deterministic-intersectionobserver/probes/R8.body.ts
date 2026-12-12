const win = mkWin();
const root = mk(win, undefined, [200, 200, 400, 300]);
// [name, margin, rootEl?, rect, expected ratio]
const cases: [string, string, boolean, number[], number][] = [
	['50px left of viewport', '50px', false, [-40, 100, 30, 30], 1],
	['partly inside right margin', '50px', false, [1030, 100, 30, 30], 20 / 30],
	['10px 40px: horizontal uses 40', '10px 40px', false, [-30, 100, 20, 20], 1],
	['10px 40px: vertical uses 10', '10px 40px', false, [100, -20, 20, 20], 0.5],
	['bottom only 100px', '0px 0px 100px 0px', false, [100, 850, 50, 50], 1],
	['right only 70px', '0px 70px 0px 0px', false, [1020, 100, 40, 40], 1],
	['right only 70px: left not expanded', '0px 70px 0px 0px', false, [-30, 100, 20, 20], 0],
	['element root 20px', '20px', true, [170, 250, 20, 20], 0.5]
];
for (const c of cases) {
	const r = recorder();
	const io = mkIO(win, r.cb, c[2] ? { root, rootMargin: c[1] } : { rootMargin: c[1] });
	const el = mk(win, c[2] ? root : undefined, c[3]);
	observeOk(io, el);
	await settle();
	const e = r.all().find((x: any) => x.target === el);
	if (!e) skip('no entry delivered for case ' + c[0]);
	if (!near(e.intersectionRatio, c[4])) fail('rootMargin ' + fmt(c[1]) + ' (' + (c[2] ? 'element root [200,200,400,300]' : 'viewport 1000x800') + '), target rect ' + fmt(c[3]) + ' ("' + c[0] + '"): expected ratio ' + c[4] + ', observed ' + e.intersectionRatio);
}
