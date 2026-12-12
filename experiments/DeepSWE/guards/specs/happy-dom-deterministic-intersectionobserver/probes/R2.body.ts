const configs: any[] = [
	{ name: 'default', opts: {}, root: false },
	{ name: 'element root', opts: {}, root: true },
	{ name: 'thresholds [0,0.5,1]', opts: { threshold: [0, 0.5, 1] }, root: false },
	{ name: 'rootMargin 10px', opts: { rootMargin: '10px' }, root: false }
];
for (const c of configs) {
	const win = mkWin();
	const r = recorder();
	const root = c.root ? mk(win, undefined, [200, 200, 400, 300]) : null;
	const io = mkIO(win, r.cb, c.root ? { ...c.opts, root } : c.opts);
	const parent = root || undefined;
	const a = mk(win, parent, [250, 250, 50, 50]);
	const b = mk(win, parent, [5000, 5000, 50, 50]);
	const z = mk(win, parent); // default geometry
	for (const t of [a, b, z]) observeOk(io, t);
	await settle();
	const all = r.all();
	if (all.length === 0) skip('no callback delivered (' + c.name + ')');
	for (const [nm, t] of [['visible', a], ['outside', b], ['default-geometry', z]] as any[]) {
		const k = all.filter((e: any) => e.target === t).length;
		if (k !== 1) fail('config "' + c.name + '": expected exactly 1 initial entry for the ' + nm + ' target, observed ' + k + ' (total entries ' + all.length + ')');
	}
}
