// R12: entity.changed accepts a RelationPair for manual pair-level change signaling.
import { scenario, finish, createChanged, relation, trait } from './lib.mts';
const R = relation({ store: { w: 0 } });
const Foo = trait({ x: 0 });

scenario('changed(pair) is pair-level', ({ w, spawn, sameSet }) => {
    const Changed = createChanged();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2)), b = spawn('b', R(t2));
    const prime = () => { for (const m of [Changed(R(t1)), Changed(R(t2)), Changed(R('*')), Changed(R)]) w.query(m); };
    prime(); prime();
    (a as any).changed(R(t1));
    let m = sameSet(w.query(Changed(R(t1))), [a]);
    if (m) return `Changed(R(t1)) after a.changed(R(t1)): ${m}`;
    m = sameSet(w.query(Changed(R(t2))), []);
    if (m) return `Changed(R(t2)) after only a.changed(R(t1)): ${m}`;
    m = sameSet(w.query(Changed(R('*'))), [a]);
    if (m) return `Changed(R('*')) after a.changed(R(t1)): ${m}`;
    m = sameSet(w.query(Changed(R)), [a]);
    if (m) return `trait-level Changed(R) after a.changed(R(t1)): ${m}`;
});
scenario('changed(pair) on an entity without that pair signals nothing', ({ w, spawn, sameSet }) => {
    const Changed = createChanged();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t2));
    for (let i = 0; i < 2; i++) { w.query(Changed(R(t1))); w.query(Changed(R('*'))); }
    (a as any).changed(R(t1)); // a has no R(t1)
    let m = sameSet(w.query(Changed(R(t1))), []);
    if (m) return `Changed(R(t1)) after a.changed(R(t1)) where a lacks R(t1): ${m}`;
    m = sameSet(w.query(Changed(R('*'))), []);
    if (m) return `Changed(R('*')) after a.changed(R(t1)) where a lacks R(t1): ${m}`;
});
scenario('changed(trait) still works', ({ w, spawn, sameSet }) => {
    const Changed = createChanged();
    const a = spawn('a', Foo);
    for (let i = 0; i < 2; i++) w.query(Changed(Foo));
    (a as any).changed(Foo);
    const m = sameSet(w.query(Changed(Foo)), [a]);
    if (m) return `Changed(Foo) after a.changed(Foo): ${m}`;
});
scenario('set(pair, value) marks that pair changed', ({ w, spawn, sameSet }) => {
    const Changed = createChanged();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1), R(t2));
    for (let i = 0; i < 2; i++) w.query(Changed(R(t1)));
    (a as any).set(R(t1), { w: 5 });
    const m = sameSet(w.query(Changed(R(t1))), [a]);
    if (m) return `Changed(R(t1)) after a.set(R(t1), {w: 5}): ${m}`;
});
finish();
