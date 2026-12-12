// R5: modifier factories are long-lived: they keep working after world.reset() and in other/new worlds.
import { scenario, finish, createWorld, createAdded, createRemoved, createChanged, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });

scenario('after world.reset()', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved(), Changed = createChanged();
    // Use the factories in the first life of the world, leaving undrained pair events behind.
    const x = spawn('x'), y = spawn('y');
    w.query(Added(R(y))); w.query(Removed(R(y))); w.query(Changed(R(y)));
    x.add(R(y));
    w.reset();
    // Second life: same factories, new entities.
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a', R(t1), R(t2));
    const queries = () => [Added(R(t1)), Added(R(t2)), Removed(R(t1)), Removed(R(t2)), Changed(R(t1)), Changed(R(t2))];
    for (let i = 0; i < 2; i++) for (const q of queries()) w.query(q);
    let m = sameSet(w.query(Added(R(t1))), []);
    if (m) return `after reset, Added(R(t1)) must start empty (no stale events from before reset): ${m}`;
    const b = spawn('b');
    w.query(Added(R(t2)));
    b.add(R(t2));
    m = sameSet(w.query(Added(R(t2))), [b]);
    if (m) return `after world.reset(), Added(R(t2)) after b.add(R(t2)): ${m}`;
    a.remove(R(t1));
    m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `after world.reset(), Removed(R(t1)) after a.remove(R(t1)): ${m}`;
    (a as any).changed(R(t2));
    m = sameSet(w.query(Changed(R(t2))), [a]);
    if (m) return `after world.reset(), Changed(R(t2)) after a.changed(R(t2)): ${m}`;
});
scenario('second world created later', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved();
    w.query(Added(R('*')));
    const w2 = createWorld();
    try {
        w2.init();
        const t1 = w2.spawn(), a = w2.spawn();
        for (let i = 0; i < 2; i++) { w2.query(Added(R(t1))); w2.query(Removed(R(t1))); }
        a.add(R(t1));
        let m = sameSet(w2.query(Added(R(t1))), [a]);
        if (m) return `in a second world, Added(R(t1)) after a.add(R(t1)): ${m}`;
        a.remove(R(t1));
        m = sameSet(w2.query(Removed(R(t1))), [a]);
        if (m) return `in a second world, Removed(R(t1)) after a.remove(R(t1)): ${m}`;
    } finally { w2.destroy(); }
});
finish();
