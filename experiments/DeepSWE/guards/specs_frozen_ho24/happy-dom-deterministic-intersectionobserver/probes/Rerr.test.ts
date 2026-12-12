import { guard, mkWindow, mk, rect } from './zz_guard_h.js';
guard('Rerr', async (report) => {
	const window = mkWindow();
	const el = mk(window, rect(1, 1, 1, 1));
	const IO = window.IntersectionObserver;
	const mustThrow = (label: string, fn: () => any) => {
		let threw = false;
		try { fn(); } catch { threw = true; }
		if (!threw) report(`${label} must throw an error, but did not`);
	};
	const mustNot = (label: string, fn: () => any) => {
		try { fn(); } catch (e: any) { report(`${label} is valid and must not throw, threw: ${e && e.message}`); }
	};
	mustThrow('new IntersectionObserver() with no callback', () => new IO());
	mustThrow('new IntersectionObserver("x") with a non-function callback', () => new IO('x'));
	mustThrow('new IntersectionObserver({}) with a non-function callback', () => new IO({}));
	mustThrow('new IntersectionObserver(null)', () => new IO(null));
	mustThrow('options.root = {} (not an Element)', () => new IO(() => {}, { root: {} }));
	mustThrow('options.root = "div" (string)', () => new IO(() => {}, { root: 'div' }));
	mustThrow('options.rootMargin = "10" (no unit)', () => new IO(() => {}, { rootMargin: '10' }));
	mustThrow('options.rootMargin = "1px 2px 3px 4px 5px" (5 values)', () => new IO(() => {}, { rootMargin: '1px 2px 3px 4px 5px' }));
	mustThrow('options.threshold = -0.1', () => new IO(() => {}, { threshold: -0.1 }));
	mustThrow('options.threshold = 1.1', () => new IO(() => {}, { threshold: 1.1 }));
	mustThrow('options.threshold = [0, 2]', () => new IO(() => {}, { threshold: [0, 2] }));
	mustThrow('options.threshold = NaN', () => new IO(() => {}, { threshold: NaN }));
	mustNot('options.threshold = [0, 0.5, 1]', () => new IO(() => {}, { threshold: [0, 0.5, 1] }));
	mustNot('options.root = element', () => new IO(() => {}, { root: el }));
	mustNot('options = undefined', () => new IO(() => {}));
	const o = new IO(() => {});
	mustThrow('observe() with no argument', () => (o as any).observe());
	mustThrow('observe(null)', () => (o as any).observe(null));
	mustThrow('observe({}) (plain object)', () => (o as any).observe({}));
	mustThrow('observe("div") (string)', () => (o as any).observe('div'));
	mustThrow('observe(document) (a Node that is not an Element)', () => (o as any).observe(window.document));
	mustThrow('observe(text node)', () => (o as any).observe(window.document.createTextNode('x')));
	mustNot('observe(element)', () => o.observe(el));
	o.disconnect();
});
