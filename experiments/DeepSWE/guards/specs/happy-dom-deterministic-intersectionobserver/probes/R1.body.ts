const win = mkWin();
let n = 0;
const io = mkIO(win, () => { n++; });
for (let i = 0; i < 3; i++) {
	const el = mk(win, undefined, [10, 10 + i * 10, 50, 50]);
	observeOk(io, el);
	if (n > 0) fail('callback was invoked synchronously inside observe() call #' + (i + 1) + '; it must be delivered asynchronously');
}
await settle();
if (n === 0) skip('callback never delivered');
