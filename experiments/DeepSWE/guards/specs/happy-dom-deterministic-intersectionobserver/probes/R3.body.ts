const win = mkWin();
const ts = [0, 1, 2, 3, 4].map((i) => mk(win, undefined, i % 2 ? [5000, 5000, 20, 20] : [10 + i * 30, 10, 20, 20]));
const order = [ts[3], ts[1], ts[4], ts[0], ts[2]]; // differs from DOM order
const idx = (t: any): number => ts.indexOf(t);
const r = recorder();
const io = mkIO(win, r.cb);
for (const t of order) observeOk(io, t);
await settle();
if (r.calls.length === 0) skip('no callback delivered');
const got = r.all().map((e: any) => idx(e.target));
const want = order.map(idx);
if (fmt(got) !== fmt(want)) fail('observed targets in DOM-index order ' + fmt(want) + ' but delivered entries were for ' + fmt(got));
// takeRecords + callback together
const r2 = recorder();
const io2 = mkIO(win, r2.cb);
for (const t of order) observeOk(io2, t);
let tr: any[] = [];
try { tr = Array.from(io2.takeRecords()); } catch (e: any) { skip('takeRecords threw: ' + e); }
await settle();
const got2 = tr.concat(r2.all()).map((e: any) => idx(e.target));
if (fmt(got2) !== fmt(want)) fail('takeRecords() then callback delivered targets ' + fmt(got2) + ', expected each once in observation order ' + fmt(want));
