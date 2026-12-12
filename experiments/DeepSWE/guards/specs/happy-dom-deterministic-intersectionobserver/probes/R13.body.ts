const win = mkWin();
const el = mk(win);
const ok = (): void => {};
const mkC = (a: any, b?: any): any => (b === undefined ? new win.IntersectionObserver(a) : new win.IntersectionObserver(a, b));
if (typeof win.IntersectionObserver !== 'function') skip('IntersectionObserver missing');
try { mkC(ok, { root: null, rootMargin: '0px 5%', threshold: [0, 1] }); } catch (e: any) { skip('valid construction threw: ' + e); }
const bad: [string, () => any][] = [];
for (const v of [undefined, null, 42, 'x', {}]) bad.push(['callback ' + fmt(v === undefined ? 'undefined' : v), () => mkC(v)]);
for (const v of ['foo', {}, 42]) bad.push(['root ' + fmt(v), () => mkC(ok, { root: v })]);
for (const v of ['abc', 'foo bar', '1px 2px 3px 4px 5px']) bad.push(['rootMargin ' + fmt(v), () => mkC(ok, { rootMargin: v })]);
for (const v of [-0.1, 1.5, [0.5, 2], [-1, 0.5]]) bad.push(['threshold ' + fmt(v), () => mkC(ok, { threshold: v })]);
const io = mkC(ok);
for (const v of [null, undefined, {}, 'div', 42]) bad.push(['observe(' + (v === undefined ? 'undefined' : fmt(v)) + ')', () => io.observe(v)]);
for (const [name, f] of bad) {
	let threw = false;
	try { f(); } catch { threw = true; }
	if (!threw) fail('invalid ' + name + ' should throw, but no error was thrown');
}
void el;
