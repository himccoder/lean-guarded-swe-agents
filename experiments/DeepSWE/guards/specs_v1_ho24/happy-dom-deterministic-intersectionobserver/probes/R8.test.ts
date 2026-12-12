import { guard, mkWindow } from './zz_guard_h.js';
guard('R8', async (report) => {
	const window = mkWindow();
	const cases: [any, number[]][] = [
		[undefined, [0]],
		[0.5, [0.5]],
		[0, [0]],
		[1, [1]],
		[[0, 0.5, 1], [0, 0.5, 1]],
		[[1, 0, 0.5], [0, 0.5, 1]],
		[[0.5, 0.25, 0.5, 1, 1, 0], [0, 0.25, 0.5, 1]]
	];
	for (const [inp, want] of cases) {
		let got: any;
		try {
			const o = new window.IntersectionObserver(() => {}, inp === undefined ? {} : { threshold: inp });
			got = Array.from(o.thresholds);
		} catch (e: any) { got = 'threw ' + (e && e.message); }
		if (JSON.stringify(got) !== JSON.stringify(want)) report(`threshold ${JSON.stringify(inp)} should expose thresholds ${JSON.stringify(want)} (sorted, unique), got ${JSON.stringify(got)}`);
	}
	const o = new window.IntersectionObserver(() => {}, { threshold: [1, 0] });
	if (!Array.isArray(o.thresholds)) report('thresholds should be an array (ReadonlyArray<number>)');
});
