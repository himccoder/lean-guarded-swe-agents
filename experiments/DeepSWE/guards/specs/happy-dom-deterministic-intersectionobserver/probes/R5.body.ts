const win = mkWin();
const cases: [any, number[]][] = [
	[0.5, [0.5]], [[1, 0, 0.5], [0, 0.5, 1]], [[0.5, 0.5, 0.25], [0.25, 0.5]],
	[[0.75, 0.25, 0.75, 0, 0], [0, 0.25, 0.75]], [1, [1]], [[0], [0]]
];
for (const [inp, exp] of cases) {
	const io = mkIO(win, () => {}, { threshold: inp });
	const t = io.thresholds;
	if (!t || typeof t.length !== 'number') fail('thresholds is not an array for threshold ' + fmt(inp) + ': ' + fmt(t));
	if (fmt(Array.from(t)) !== fmt(exp)) fail('{threshold: ' + fmt(inp) + '}.thresholds expected ' + fmt(exp) + ', observed ' + fmt(Array.from(t)));
}
