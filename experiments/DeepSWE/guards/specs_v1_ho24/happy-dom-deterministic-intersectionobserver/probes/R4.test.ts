import { guard, mkWindow, mk, rect, wait } from './zz_guard_h.js';
guard('R4', async (report) => {
	const window = mkWindow();
	// mixed geometry: inside, outside, partial, inside; observation order must be kept regardless
	const ts = [
		mk(window, rect(10, 10, 20, 20)),
		mk(window, rect(900, 900, 20, 20)),
		mk(window, rect(190, 90, 40, 40)),
		mk(window, rect(50, 50, 10, 10)),
		mk(window, rect(0, 0, 0, 0))
	];
	const batches: any[][] = [];
	const o = new window.IntersectionObserver((e: any[]) => batches.push([...e]));
	for (const t of [ts[2], ts[0], ts[4], ts[1], ts[3]]) o.observe(t);
	await wait();
	const order = batches.flat().map((e: any) => ts.indexOf(e.target));
	const want = [2, 0, 4, 1, 3];
	if (order.join(',') !== want.join(',')) report(`entries must follow observation order: observed targets #${want.join(',#')}, delivered #${order.join(',#')} (target index into creation order)`);
	if (batches.length > 1) {
		// all in one cycle is expected, but only report when spread out of order handled above
	}
});
