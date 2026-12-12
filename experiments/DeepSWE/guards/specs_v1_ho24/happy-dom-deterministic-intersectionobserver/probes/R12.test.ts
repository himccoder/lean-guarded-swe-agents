import { guard, mkWindow, mk, rect, wait } from './zz_guard_h.js';
guard('R12', async (report) => {
	const window = mkWindow();
	const a = mk(window, rect(10, 10, 20, 20));
	const b = mk(window, rect(300, 10, 20, 20));
	let calls = 0;
	const o = new window.IntersectionObserver(() => { calls++; });
	o.observe(a); o.observe(b);
	o.disconnect();
	if (o.takeRecords().length !== 0) report('after disconnect(), takeRecords() must return [] (pending records cleared)');
	await wait();
	if (calls !== 0) report('disconnect() right after observe() must cancel delivery; callback was invoked ' + calls + ' time(s)');
	// observer is reusable after disconnect
	o.observe(a);
	await wait();
	if (calls !== 1) report('observe() after disconnect() should work again and deliver 1 batch, callback calls=' + calls);
	// disconnect then more observe-free time: no further deliveries
	const before = calls;
	o.disconnect();
	await wait();
	if (calls !== before) report('no deliveries expected after disconnect(), calls went ' + before + ' -> ' + calls);
});
