// R10: different pair targets produce distinct cached queries (and identical params still share one).
import { scenario, finish, createAdded, createRemoved, createQuery, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });
const Q = relation();

scenario('createQuery identity', ({ spawn }) => {
    const Added = createAdded(), Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = createQuery(Added(R(t1))), b = createQuery(Added(R(t2))), c = createQuery(Added(R('*')));
    if (a === b || a.hash === b.hash) return `createQuery(Added(R(t1))) and createQuery(Added(R(t2))) must be distinct cached queries (hash ${a.hash} vs ${b.hash})`;
    if (a === c || a.hash === c.hash || b.hash === c.hash) return `Added(R(t1)), Added(R(t2)) and Added(R('*')) must have distinct hashes (${a.hash} | ${b.hash} | ${c.hash})`;
    if (createQuery(Added(R(t1))) !== a) return `createQuery(Added(R(t1))) called twice must return the same cached query`;
    const r1 = createQuery(Removed(R(t1))), r2 = createQuery(Removed(R(t2)));
    if (r1.hash === r2.hash) return `Removed(R(t1)) and Removed(R(t2)) must have distinct hashes (${r1.hash})`;
    if (a.hash === r1.hash) return `Added(R(t1)) and Removed(R(t1)) must have distinct hashes (${a.hash})`;
    const q1 = createQuery(Added(R(t1)), Added(Q(t1))), q2 = createQuery(Added(R(t1)), Added(Q(t2)));
    if (q1 === q2 || q1.hash === q2.hash) return `queries differing only in the target of Added(Q(..)) must be distinct (hash ${q1.hash})`;
});
scenario('non-Or queries with different targets give different results', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a'), b = spawn('b');
    for (let i = 0; i < 2; i++) { w.query(Added(R(t1))); w.query(Added(R(t2))); }
    a.add(R(t1)); b.add(R(t2));
    let m = sameSet(w.query(Added(R(t2))), [b]);
    if (m) return `query(Added(R(t2))) with query(Added(R(t1))) also live: ${m}`;
    m = sameSet(w.query(Added(R(t1))), [a]);
    if (m) return `query(Added(R(t1))): ${m}`;
});
finish();
