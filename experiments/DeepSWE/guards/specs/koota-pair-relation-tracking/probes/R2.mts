// R2: the target '*' acts as a wildcard (any target of that relation), also for non-first/non-last events.
import { scenario, finish, createAdded, createRemoved, createChanged, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });
const Q = relation();

scenario('Added(R("*"))', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a');
    w.query(Added(R('*'))); w.query(Added(R('*')));
    a.add(R(t1));
    let m = sameSet(w.query(Added(R('*'))), [a]);
    if (m) return `Added(R('*')) after first a.add(R(t1)): ${m}`;
    a.add(R(t2)); // non-first pair
    m = sameSet(w.query(Added(R('*'))), [a]);
    if (m) return `Added(R('*')) after non-first a.add(R(t2)): ${m}`;
    a.add(Q(t1)); // other relation must not trigger
    m = sameSet(w.query(Added(R('*'))), []);
    if (m) return `Added(R('*')) after only a.add(Q(t1)) (different relation): ${m}`;
});
scenario('Removed(R("*"))', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2));
    w.query(Removed(R('*'))); w.query(Removed(R('*')));
    a.remove(R(t1)); // non-last
    let m = sameSet(w.query(Removed(R('*'))), [a]);
    if (m) return `Removed(R('*')) after non-last a.remove(R(t1)): ${m}`;
    a.remove(R(t2)); // last
    m = sameSet(w.query(Removed(R('*'))), [a]);
    if (m) return `Removed(R('*')) after last a.remove(R(t2)): ${m}`;
});
scenario('Changed(R("*"))', ({ w, spawn, sameSet }) => {
    const Changed = createChanged();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2));
    w.query(Changed(R('*'))); w.query(Changed(R('*')));
    (a as any).changed(R(t2));
    const m = sameSet(w.query(Changed(R('*'))), [a]);
    if (m) return `Changed(R('*')) after a.changed(R(t2)): ${m}`;
});
scenario('wildcard and specific coexist', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1));
    for (let i = 0; i < 2; i++) { w.query(Added(R('*'))); w.query(Added(R(t1))); w.query(Added(R(t2))); }
    a.add(R(t2));
    let m = sameSet(w.query(Added(R('*'))), [a]);
    if (m) return `Added(R('*')) with Added(R(t1)) also registered: ${m}`;
    m = sameSet(w.query(Added(R(t2))), [a]);
    if (m) return `Added(R(t2)): ${m}`;
    m = sameSet(w.query(Added(R(t1))), []);
    if (m) return `Added(R(t1)) after only a.add(R(t2)): ${m}`;
});
finish();
