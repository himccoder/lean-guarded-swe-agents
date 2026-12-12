// R6: within an observation window, opposite pair events on the SAME target cancel (different targets do not).
import { scenario, finish, createAdded, createRemoved, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });

scenario('add then remove same target', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), a = spawn('a');
    for (let i = 0; i < 2; i++) w.query(Added(R(t1)));
    a.add(R(t1));
    a.remove(R(t1));
    const m = sameSet(w.query(Added(R(t1))), []);
    if (m) return `Added(R(t1)) after a.add(R(t1)) then a.remove(R(t1)) in one window: ${m}`;
});
scenario('add then remove same target (entity keeps another pair)', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a', R(t2));
    for (let i = 0; i < 2; i++) w.query(Added(R(t1)));
    a.add(R(t1));
    a.remove(R(t1));
    const m = sameSet(w.query(Added(R(t1))), []);
    if (m) return `Added(R(t1)) after add+remove of R(t1) on an entity that also has R(t2): ${m}`;
});
scenario('remove then add same target', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a', R(t1), R(t2));
    for (let i = 0; i < 2; i++) w.query(Removed(R(t1)));
    a.remove(R(t1));
    a.add(R(t1));
    const m = sameSet(w.query(Removed(R(t1))), []);
    if (m) return `Removed(R(t1)) after a.remove(R(t1)) then a.add(R(t1)) in one window: ${m}`;
});
scenario('different targets do not cancel', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a', R(t2));
    for (let i = 0; i < 2; i++) { w.query(Added(R(t1))); w.query(Removed(R(t2))); }
    a.add(R(t1));
    a.remove(R(t2));
    let m = sameSet(w.query(Added(R(t1))), [a]);
    if (m) return `Added(R(t1)) after a.add(R(t1)) and a.remove(R(t2)) (different targets): ${m}`;
    m = sameSet(w.query(Removed(R(t2))), [a]);
    if (m) return `Removed(R(t2)) after a.add(R(t1)) and a.remove(R(t2)) (different targets): ${m}`;
});
finish();
