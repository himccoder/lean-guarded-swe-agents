const win = mkWin();
const r = recorder();
const io = mkIO(win, r.cb);
const a = mk(win, undefined, [100, 100, 50, 50]);
const b = mk(win, undefined, [300, 100, 50, 50]);
observeOk(io, a); observeOk(io, b);
await settle();
if (!r.all().length) skip('no initial entries');
try { io.unobserve(a); } catch (e: any) { fail('unobserve(target) threw: ' + e); }
const before = r.all().length;
setRect(win, a, [5000, 5000, 50, 50]);
setRect(win, b, [5000, 5000, 50, 50]);
await nudge(win, [a, b]);
const fresh = r.all().slice(before);
if (!fresh.some((e: any) => e.target === b)) skip('still-observed target b was not re-evaluated after moving; cannot probe unobserve');
if (fresh.some((e: any) => e.target === a)) fail('unobserve(a) was called, but a later entry was still delivered for a (it moved out of the viewport; entries for b were delivered)');
let tr: any[] = [];
try { tr = Array.from(io.takeRecords()); } catch {}
if (tr.some((e: any) => e.target === a)) fail('takeRecords() contains an entry for a target after unobserve(target)');
