const win = mkWin();
const root = mk(win, undefined, [200, 200, 400, 300]);
const cases: [string, number[], number, boolean][] = [
	['inside root', [250, 250, 100, 100], 1, true],
	['half left of root', [150, 300, 100, 100], 0.5, true],
	['half below root', [300, 450, 100, 100], 0.5, true],
	['outside root but inside viewport', [700, 600, 100, 100], 0, false]
];
const r = recorder();
const io = mkIO(win, r.cb, { root });
const els = cases.map((c) => mk(win, root, c[1]));
els.forEach((e) => observeOk(io, e));
await settle();
if (!r.calls.length) skip('no callback delivered');
cases.forEach((c, i) => {
	const e = r.all().find((x: any) => x.target === els[i]);
	if (!e) fail('element root: no entry for target "' + c[0] + '"');
	if (!near(e.intersectionRatio, c[2]) || e.isIntersecting !== c[3]) fail('root element rect [200,200,400,300], target "' + c[0] + '" rect ' + fmt(c[1]) + ': expected ratio ' + c[2] + ' isIntersecting ' + c[3] + ', observed ratio ' + e.intersectionRatio + ' isIntersecting ' + e.isIntersecting);
});
