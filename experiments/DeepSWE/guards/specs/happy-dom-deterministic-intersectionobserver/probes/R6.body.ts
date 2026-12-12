const win = mkWin();
const cases: [string, number[], number, boolean][] = [
	['inside', [100, 100, 200, 100], 1, true],
	['left straddle', [-50, 100, 100, 100], 0.5, true],
	['top straddle', [100, -25, 100, 100], 0.75, true],
	['corner straddle', [-50, -50, 100, 100], 0.25, true],
	['right straddle', [950, 100, 100, 100], 0.5, true],
	['bottom straddle', [100, 750, 100, 100], 0.5, true],
	['far outside', [2000, 2000, 100, 100], 0, false]
];
const r = recorder();
const io = mkIO(win, r.cb);
const els = cases.map((c) => mk(win, undefined, c[1]));
els.forEach((e) => observeOk(io, e));
await settle();
if (!r.calls.length) skip('no callback delivered');
cases.forEach((c, i) => {
	const e = r.all().find((x: any) => x.target === els[i]);
	if (!e) fail('viewport root: no entry for target "' + c[0] + '" rect ' + fmt(c[1]));
	if (!near(e.intersectionRatio, c[2]) || e.isIntersecting !== c[3]) fail('viewport 1000x800, target "' + c[0] + '" rect [x,y,w,h]=' + fmt(c[1]) + ': expected ratio ' + c[2] + ' isIntersecting ' + c[3] + ', observed ratio ' + e.intersectionRatio + ' isIntersecting ' + e.isIntersecting);
});
