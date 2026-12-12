const win = mkWin();
const root = mk(win, undefined, [200, 200, 400, 300]);
const cases: [string, any, boolean, number[], number][] = [
	['viewport inside', {}, false, [100, 100, 0, 0], 1],
	['viewport outside', {}, false, [5000, 5000, 0, 0], 0],
	['viewport, in margin', { rootMargin: '20px' }, false, [-10, 100, 0, 0], 1],
	['viewport, beyond margin', { rootMargin: '20px' }, false, [-30, 100, 0, 0], 0],
	['element root inside', {}, true, [300, 300, 0, 0], 1],
	['element root outside', {}, true, [700, 700, 0, 0], 0],
	['element root, in margin', { rootMargin: '20px' }, true, [185, 300, 0, 0], 1],
	['element root, beyond margin', { rootMargin: '20px' }, true, [150, 300, 0, 0], 0]
];
for (const c of cases) {
	const r = recorder();
	const io = mkIO(win, r.cb, c[2] ? { ...c[1], root } : c[1]);
	const el = mk(win, c[2] ? root : undefined, c[3]);
	observeOk(io, el);
	await settle();
	const e = r.all().find((x: any) => x.target === el);
	if (!e) skip('no entry delivered for ' + c[0]);
	if (e.intersectionRatio !== c[4]) fail('zero-area target "' + c[0] + '" rect ' + fmt(c[3]) + ' options ' + fmt(c[1]) + ': expected ratio ' + c[4] + ', observed ' + e.intersectionRatio);
}
