import { guard, mkWindow } from './zz_guard_h.js';
guard('R6', async (report) => {
	const window = mkWindow();
	const mk = (rm: string) => new window.IntersectionObserver(() => {}, { rootMargin: rm });
	const valid = ['10px', '10%', '1px 2px', '1px 2%', '1px 2px 3px', '1px 2px 3px 4px', '5% 10px 15% 20px', '-5px', '0px', '1.5px 2.5%', '  10px   20px '];
	for (const v of valid) {
		try { mk(v); } catch (e: any) { report(`new IntersectionObserver(cb, {rootMargin: ${JSON.stringify(v)}}) must be accepted (1-4 values, px or %), but threw: ${e && e.message}`); }
	}
	const invalid = ['10', '10em', 'abc', '1px 2px 3px 4px 5px', '10px foo', '10vh'];
	for (const v of invalid) {
		let threw = false;
		try { mk(v); } catch { threw = true; }
		if (!threw) report(`rootMargin ${JSON.stringify(v)} is not 1-4 px/% values and must throw, but the constructor succeeded`);
	}
});
