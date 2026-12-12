const win = mkWin();
// part 1: disconnect before first delivery
const r = recorder();
const io = mkIO(win, r.cb);
const a = mk(win, undefined, [10, 10, 50, 50]);
const b = mk(win, undefined, [100, 10, 50, 50]);
observeOk(io, a); observeOk(io, b);
const rk = recorder();
const ioK = mkIO(win, rk.cb);
observeOk(ioK, mk(win, undefined, [10, 100, 50, 50]));
try { io.disconnect(); } catch (e: any) { fail('disconnect() threw: ' + e); }
let tr: any[] = [];
try { tr = Array.from(io.takeRecords()); } catch (e: any) { skip('takeRecords threw: ' + e); }
if (tr.length) fail('after observe(a), observe(b), disconnect(): takeRecords() should be empty (pending records cleared), observed ' + tr.length + ' records');
await settle();
if (!rk.calls.length) skip('control observer (not disconnected) delivered nothing; cannot evaluate');
if (r.calls.length) fail('after observe(a), observe(b), disconnect() the callback was still invoked with ' + r.all().length + ' entries; disconnect must stop delivery and clear pending records');
// part 2: disconnect after delivery stops future entries
const win2 = mkWin();
const r2 = recorder(); const rc = recorder();
const io2 = mkIO(win2, r2.cb); const ctl = mkIO(win2, rc.cb);
const c = mk(win2, undefined, [10, 10, 50, 50]);
const d = mk(win2, undefined, [100, 10, 50, 50]);
observeOk(io2, c); observeOk(ctl, d);
await settle();
if (!r2.all().length) return;
io2.disconnect();
const n2 = r2.all().length, nc = rc.all().length;
setRect(win2, c, [5000, 5000, 50, 50]); setRect(win2, d, [5000, 5000, 50, 50]);
await nudge(win2, [c, d]);
if (rc.all().length === nc) return; // control never re-evaluated: nothing to conclude
if (r2.all().length > n2) fail('after disconnect(), a later geometry change still delivered entries to the callback while a control observer received its own');
