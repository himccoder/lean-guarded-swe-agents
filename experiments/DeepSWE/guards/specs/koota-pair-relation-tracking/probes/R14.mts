// R14: existing trait-level tracking (plain traits and whole relations) keeps its behavior.
import { scenario, finish, createAdded, createRemoved, createChanged, relation, trait, createQuery } from './lib.mts';
const R = relation({ store: { w: 0 } });
const Foo = trait({ x: 0 });

scenario('Added(Foo)/Removed(Foo)/Changed(Foo)', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved(), Changed = createChanged();
    const a = spawn('a'), b = spawn('b', Foo);
    for (let i = 0; i < 2; i++) { w.query(Added(Foo)); w.query(Removed(Foo)); w.query(Changed(Foo)); }
    a.add(Foo);
    let m = sameSet(w.query(Added(Foo)), [a]);
    if (m) return `Added(Foo) after a.add(Foo): ${m}`;
    b.remove(Foo);
    m = sameSet(w.query(Removed(Foo)), [b]);
    if (m) return `Removed(Foo) after b.remove(Foo): ${m}`;
    a.set(Foo, { x: 3 });
    m = sameSet(w.query(Changed(Foo)), [a]);
    if (m) return `Changed(Foo) after a.set(Foo, {x: 3}): ${m}`;
    m = sameSet(w.query(Added(Foo)), []);
    if (m) return `Added(Foo) must be drained after being read: ${m}`;
});
scenario('trait-level Added(R)/Removed(R) on whole relation', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a');
    for (let i = 0; i < 2; i++) { w.query(Added(R)); w.query(Removed(R)); }
    a.add(R(t1));
    let m = sameSet(w.query(Added(R)), [a]);
    if (m) return `Added(R) (whole relation) after first pair a.add(R(t1)): ${m}`;
    a.add(R(t2)); // non-first pair: trait-level Added(R) keeps NOT firing
    m = sameSet(w.query(Added(R)), []);
    if (m) return `Added(R) (whole relation) after non-first pair a.add(R(t2)) must stay empty: ${m}`;
    w.query(Removed(R));
    a.remove(R(t1)); // non-last removal: trait-level Removed(R) keeps NOT firing
    m = sameSet(w.query(Removed(R)), []);
    if (m) return `Removed(R) (whole relation) after non-last a.remove(R(t1)) must stay empty: ${m}`;
    a.remove(R(t2));
    m = sameSet(w.query(Removed(R)), [a]);
    if (m) return `Removed(R) (whole relation) after last pair removed: ${m}`;
});
scenario('Added(Foo) modifier objects and queries unchanged', ({ spawn }) => {
    const Added = createAdded();
    const mod = Added(Foo);
    if (typeof mod.type !== 'string' || !mod.type.startsWith('added-') || mod.traits.length !== 1 || mod.traits[0] !== Foo)
        return `Added(Foo) must still produce a modifier with type 'added-<id>' and traits [Foo]`;
    if (createQuery(mod) !== createQuery(Added(Foo))) return `createQuery(Added(Foo)) must be cached across calls`;
});
finish();
