const win = mkWin();
const cases: [any, string][] = [
	['10px', '10px 10px 10px 10px'], ['10px 20px', '10px 20px 10px 20px'],
	['1px 2px 3px', '1px 2px 3px 2px'], ['1px 2px 3px 4px', '1px 2px 3px 4px'],
	['10%', '10% 10% 10% 10%'], ['5% 10px', '5% 10px 5% 10px'],
	['10% 20% 30%', '10% 20% 30% 20%'], ['0px', '0px 0px 0px 0px']
];
for (const [inp, exp] of cases) {
	const io = mkIO(win, () => {}, { rootMargin: inp });
	if (io.rootMargin !== exp) fail('new IntersectionObserver(cb, {rootMargin: ' + fmt(inp) + '}).rootMargin expected ' + fmt(exp) + ', observed ' + fmt(io.rootMargin));
}
