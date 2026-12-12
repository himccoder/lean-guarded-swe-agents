for (const useRoot of [false, true]) {
	const win = mkWin();
	const root = mk(win, undefined, [200, 200, 400, 300]);
	const r = recorder();
	const io = mkIO(win, r.cb, useRoot ? { root, threshold: [0.25, 0.75] } : { threshold: [0.25, 0.75] });
	// positions: full (ratio 1), half (0.5), low (0.1)
	const pos = useRoot
		? { full: [300, 300, 100, 100], half: [150, 300, 100, 100], low: [110, 300, 100, 100] }
		: { full: [100, 100, 100, 100], half: [-50, 100, 100, 100], low: [-90, 100, 100, 100] };
	const el = mk(win, useRoot ? root : undefined, pos.full);
	observeOk(io, el);
	await settle();
	if (!r.all().length) skip('no initial entry');
	const steps: [string, number[], number][] = [['crosses 0.75 downward', pos.half, 0.5], ['crosses 0.25 downward', pos.low, 0.1], ['crosses both upward', pos.full, 1]];
	let got = 0;
	for (const s of steps) {
		const before = r.all().length;
		setRect(win, el, s[1]);
		await nudge(win, [el]);
		const fresh = r.all().slice(before);
		if (fresh.length === 0) {
			if (got === 0) skip('target geometry change was never re-evaluated after DOM/viewport nudges; cannot probe crossings');
			fail((useRoot ? 'element root' : 'viewport') + ', thresholds [0.25,0.75]: target ratio moved so that it ' + s[0] + ' (expected ratio ' + s[2] + ') but no new entry was delivered');
		}
		got++;
		const last = fresh[fresh.length - 1];
		if (!near(last.intersectionRatio, s[2])) fail('after target ' + s[0] + ': expected new entry with ratio ' + s[2] + ', observed ratio ' + last.intersectionRatio);
	}
}
