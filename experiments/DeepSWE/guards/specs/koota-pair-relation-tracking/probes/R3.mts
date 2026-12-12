// R3: non-first pair additions and non-last pair removals are detected at pair level.
import { scenario, finish, createAdded, createRemoved, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });

scenario('non-first addition', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), t3 = spawn('t3');
    const a = spawn('a', R(t1)); // entity already has the relation trait
    for (let i = 0; i < 2; i++) { w.query(Added(R(t1))); w.query(Added(R(t2))); w.query(Added(R(t3))); }
    a.add(R(t2));
    let m = sameSet(w.query(Added(R(t2))), [a]);
    if (m) return `Added(R(t2)) after a.add(R(t2)) when a already had R(t1): ${m}`;
    m = sameSet(w.query(Added(R(t1))), []);
    if (m) return `Added(R(t1)) must stay empty (R(t1) was added before the window): ${m}`;
    a.add(R(t3)); // second non-first addition in a later window
    m = sameSet(w.query(Added(R(t3))), [a]);
    if (m) return `Added(R(t3)) after a.add(R(t3)) as third pair: ${m}`;
});
scenario('non-last removal', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2'), t3 = spawn('t3');
    const a = spawn('a', R(t1), R(t2), R(t3));
    for (let i = 0; i < 2; i++) { w.query(Removed(R(t1))); w.query(Removed(R(t2))); w.query(Removed(R(t3))); }
    a.remove(R(t2));
    let m = sameSet(w.query(Removed(R(t2))), [a]);
    if (m) return `Removed(R(t2)) after non-last a.remove(R(t2)) (a keeps R(t1),R(t3)): ${m}`;
    m = sameSet(w.query(Removed(R(t1))), []);
    if (m) return `Removed(R(t1)) must stay empty: ${m}`;
    a.remove(R(t1));
    m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `Removed(R(t1)) after a.remove(R(t1)) (a keeps R(t3)): ${m}`;
});
scenario('remove(R("*")) removes every pair', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2));
    for (let i = 0; i < 2; i++) { w.query(Removed(R(t1))); w.query(Removed(R(t2))); }
    a.remove(R('*'));
    let m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `Removed(R(t1)) after a.remove(R('*')): ${m}`;
    m = sameSet(w.query(Removed(R(t2))), [a]);
    if (m) return `Removed(R(t2)) after a.remove(R('*')): ${m}`;
});
finish();
