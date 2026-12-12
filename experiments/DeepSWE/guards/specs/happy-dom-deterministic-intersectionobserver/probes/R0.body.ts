const win = mkWin();
const IO = win.IntersectionObserver;
if (typeof IO !== 'function') fail('window.IntersectionObserver is not a constructor');
const r = recorder();
let io: any;
try { io = new IO(r.cb, {}); } catch (e: any) { fail('new IntersectionObserver(cb, {}) threw: ' + e); }
for (const m of ['observe', 'unobserve', 'disconnect', 'takeRecords']) {
	if (typeof io[m] !== 'function') fail('IntersectionObserver.prototype.' + m + ' is missing');
}
const el = mk(win, undefined, [10, 10, 100, 100]);
try { io.observe(el); } catch (e: any) { fail('observe(target) threw: ' + e); }
await sleep(400);
if (r.calls.length < 1) fail('observe(target) on a visible element delivered no callback within 400ms; expected one entry for the target');
if (!r.all().some((e: any) => e.target === el)) fail('callback entries did not contain the observed target');
