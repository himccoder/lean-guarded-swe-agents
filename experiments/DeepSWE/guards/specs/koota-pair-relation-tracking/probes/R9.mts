// R9: pair modifiers compose with Or.
import { scenario, finish, createAdded, createRemoved, createChanged, relation, Or } from './lib.mts';
const R = relation({ store: { w: 0 } });

scenario('Or(Added(pair), Added(pair))', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), t3 = spawn('t3');
    const a = spawn('a'), b = spawn('b'), c = spawn('c'), d = spawn('d');
    const q = () => Or(Added(R(t1)), Added(R(t2)));
    for (let i = 0; i < 2; i++) w.query(q());
    a.add(R(t1)); b.add(R(t2)); c.add(R(t3));
    const m = sameSet(w.query(q()), [a, b]);
    if (m) return `query(Or(Added(R(t1)), Added(R(t2)))) after a.add(R(t1)), b.add(R(t2)), c.add(R(t3)): ${m}`;
});
scenario('Or(Added(pair), Removed(pair))', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a'), b = spawn('b', R(t2)), c = spawn('c', R(t1)), d = spawn('d', R(t2));
    const q = () => Or(Added(R(t1)), Removed(R(t2)));
    for (let i = 0; i < 2; i++) w.query(q());
    a.add(R(t1));      // Added(R(t1))
    b.remove(R(t2));   // Removed(R(t2))
    // c: nothing; d: still has R(t2)
    const m = sameSet(w.query(q()), [a, b]);
    if (m) return `query(Or(Added(R(t1)), Removed(R(t2)))): ${m}`;
});
scenario('Or(Changed(pair), Changed(pair)) and wildcard', ({ w, spawn, sameSet }) => {
    const Changed = createChanged();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2)), b = spawn('b', R(t1), R(t2));
    const q = () => Or(Changed(R(t1)), Changed(R('*')));
    for (let i = 0; i < 2; i++) w.query(q());
    (a as any).changed(R(t2));
    const m = sameSet(w.query(q()), [a]);
    if (m) return `query(Or(Changed(R(t1)), Changed(R('*')))) after a.changed(R(t2)): ${m}`;
});
finish();
