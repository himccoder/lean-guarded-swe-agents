// R1: Added/Removed/Changed accept a RelationPair and distinguish WHICH pair changed.
import { scenario, finish, createAdded, createRemoved, createChanged, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });

scenario('Added(pair)', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a');
    w.query(Added(R(t1))); w.query(Added(R(t2)));
    a.add(R(t1));
    let m = sameSet(w.query(Added(R(t1))), [a]);
    if (m) return `Added(R(t1)) after a.add(R(t1)): ${m}`;
    m = sameSet(w.query(Added(R(t2))), []);
    if (m) return `Added(R(t2)) after only a.add(R(t1)): ${m}`;
});
scenario('Removed(pair)', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2));
    w.query(Removed(R(t1))); w.query(Removed(R(t2)));
    w.query(Removed(R(t1))); w.query(Removed(R(t2)));
    a.remove(R(t1));
    let m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `Removed(R(t1)) after a.remove(R(t1)) (a keeps R(t2)): ${m}`;
    m = sameSet(w.query(Removed(R(t2))), []);
    if (m) return `Removed(R(t2)) after only a.remove(R(t1)): ${m}`;
});
scenario('Changed(pair)', ({ w, spawn, sameSet }) => {
    const Changed = createChanged();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2));
    w.query(Changed(R(t1))); w.query(Changed(R(t2)));
    w.query(Changed(R(t1))); w.query(Changed(R(t2)));
    (a as any).changed(R(t1));
    let m = sameSet(w.query(Changed(R(t1))), [a]);
    if (m) return `Changed(R(t1)) after a.changed(R(t1)): ${m}`;
    m = sameSet(w.query(Changed(R(t2))), []);
    if (m) return `Changed(R(t2)) after only a.changed(R(t1)): ${m}`;
});
finish();
