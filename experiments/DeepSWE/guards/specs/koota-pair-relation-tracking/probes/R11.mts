// R11: pair modifiers combined with regular trait parameters (and other params) satisfy ALL constraints.
import { scenario, finish, createAdded, createRemoved, relation, trait, Not } from './lib.mts';
const R = relation({ store: { w: 0 } });
const Q = relation();
const Foo = trait({ x: 0 });
const Bar = trait();

scenario('Added(pair) + required trait', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', Foo), b = spawn('b'), c = spawn('c', Foo), d = spawn('d');
    for (let i = 0; i < 2; i++) w.query(Added(R(t1)), Foo);
    a.add(R(t1));          // has Foo + event -> match
    b.add(R(t1));          // event but no Foo
    c.add(R(t2));          // Foo but wrong pair
    d.add(R(t1)); d.add(Foo); // event first, trait later -> match at read time
    const m = sameSet(w.query(Added(R(t1)), Foo), [a, d]);
    if (m) return `query(Added(R(t1)), Foo): ${m}`;
});
scenario('Added(pair) + Not(trait)', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1');
    const a = spawn('a', Foo), b = spawn('b');
    for (let i = 0; i < 2; i++) w.query(Added(R(t1)), Not(Foo));
    a.add(R(t1)); b.add(R(t1));
    const m = sameSet(w.query(Added(R(t1)), Not(Foo)), [b]);
    if (m) return `query(Added(R(t1)), Not(Foo)): ${m}`;
});
scenario('Removed(pair) + required trait', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', Foo, R(t1), R(t2)), b = spawn('b', R(t1), R(t2));
    for (let i = 0; i < 2; i++) w.query(Removed(R(t1)), Foo);
    a.remove(R(t1)); b.remove(R(t1));
    const m = sameSet(w.query(Removed(R(t1)), Foo), [a]);
    if (m) return `query(Removed(R(t1)), Foo): ${m}`;
});
scenario('two pair modifiers in one query (all must hold)', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a'), b = spawn('b'), c = spawn('c');
    for (let i = 0; i < 2; i++) w.query(Added(R(t1)), Added(R(t2)));
    a.add(R(t1)); a.add(R(t2));
    b.add(R(t1));
    c.add(R(t2));
    const m = sameSet(w.query(Added(R(t1)), Added(R(t2))), [a]);
    if (m) return `query(Added(R(t1)), Added(R(t2))): ${m}`;
});
scenario('Added(pair) + plain relation pair filter', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t5 = spawn('t5');
    const a = spawn('a', Q(t5)), b = spawn('b');
    for (let i = 0; i < 2; i++) w.query(Added(R(t1)), Q(t5));
    a.add(R(t1)); b.add(R(t1));
    const m = sameSet(w.query(Added(R(t1)), Q(t5)), [a]);
    if (m) return `query(Added(R(t1)), Q(t5)): ${m}`;
});
finish();
