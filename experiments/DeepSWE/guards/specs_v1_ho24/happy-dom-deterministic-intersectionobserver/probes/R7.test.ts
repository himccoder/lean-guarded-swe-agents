import { guard, mkWindow } from './zz_guard_h.js';
guard('R7', async (report) => {
	const window = mkWindow();
	const cases: [string | undefined, string][] = [
		[undefined, '0px 0px 0px 0px'],
		['10px', '10px 10px 10px 10px'],
		['10px 20px', '10px 20px 10px 20px'],
		['10px 20px 30px', '10px 20px 30px 20px'],
		['10px 20px 30px 40px', '10px 20px 30px 40px'],
		['5%', '5% 5% 5% 5%'],
		['5% 10px', '5% 10px 5% 10px'],
		['1px 2% 3px', '1px 2% 3px 2%'],
		['-10px', '-10px -10px -10px -10px'],
		['  10px   20px ', '10px 20px 10px 20px']
	];
	for (const [inp, want] of cases) {
		let got: any;
		try {
			const o = new window.IntersectionObserver(() => {}, inp === undefined ? {} : { rootMargin: inp });
			got = o.rootMargin;
		} catch (e: any) { got = 'threw ' + (e && e.message); }
		if (got !== want) report(`rootMargin ${inp === undefined ? '(unset)' : JSON.stringify(inp)} should be exposed as ${JSON.stringify(want)}, got ${JSON.stringify(got)}`);
	}
});
