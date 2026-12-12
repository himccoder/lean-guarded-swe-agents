// R8: entity destruction fires a pair-level removal for every active pair.
import { scenario, finish, createRemoved, relation, trait } from './lib.mts';
const R = relation({ store: { w: 0 } });
const Foo = trait({ x: 0 });

scenario('destroying the source entity', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2'), t3 = spawn('t3');
    const a = spawn('a', R(t1), R(t2)), b = spawn('b', R(t3));
    const prime = () => { for (const m of [Removed(R(t1)), Removed(R(t2)), Removed(R(t3)), Removed(R('*'))]) w.query(m); };
    prime(); prime();
    a.destroy();
    let m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `Removed(R(t1)) after destroying a (which had R(t1) and R(t2)): ${m}`;
    m = sameSet(w.query(Removed(R(t2))), [a]);
    if (m) return `Removed(R(t2)) after destroying a (which had R(t1) and R(t2)): ${m}`;
    m = sameSet(w.query(Removed(R(t3))), []);
    if (m) return `Removed(R(t3)) after destroying a (b still has R(t3)): ${m}`;
    m = sameSet(w.query(Removed(R('*'))), [a]);
    if (m) return `Removed(R('*')) after destroying a: ${m}`;
});
scenario('destroying an entity with a single pair and other traits', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1');
    const a = spawn('a', Foo, R(t1));
    for (let i = 0; i < 2; i++) { w.query(Removed(R(t1))); w.query(Removed(R(t1)), Foo); }
    a.destroy();
    let m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `Removed(R(t1)) after destroying a (single pair): ${m}`;
});
scenario('destroying the target entity', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2));
    for (let i = 0; i < 2; i++) { w.query(Removed(R(t1))); w.query(Removed(R(t2))); }
    t1.destroy();
    let m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `Removed(R(t1)) on source a after destroying its target t1: ${m}`;
    m = sameSet(w.query(Removed(R(t2))), []);
    if (m) return `Removed(R(t2)) after destroying t1 only: ${m}`;
});
finish();
