// R13 (ambiguous, recommended reading): iterating a pair-tracked query resolves the data of the tracked target.
import { scenario, finish, createAdded, createChanged, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });          // non-exclusive: raw store holds one value per target
const RE = relation({ exclusive: true, store: { w: 0 } });

scenario('readEach on Added(R(t2))', ({ w, spawn }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a'), b = spawn('b');
    for (let i = 0; i < 2; i++) w.query(Added(R(t2)));
    a.add(R(t1, { w: 10 }), R(t2, { w: 20 }));
    b.add(R(t2, { w: 7 }));
    const seen = new Map<any, any>();
    w.query(Added(R(t2))).readEach((state: any[], e: any) => { seen.set(e, state[0]?.w); });
    if (seen.get(a) !== 20) return `readEach(Added(R(t2))) for a (R(t1,{w:10}), R(t2,{w:20})): expected state[0].w === 20 (data of target t2), got ${JSON.stringify(seen.get(a))}`;
    if (seen.get(b) !== 7) return `readEach(Added(R(t2))) for b (R(t2,{w:7})): expected state[0].w === 7, got ${JSON.stringify(seen.get(b))}`;
});
scenario('readEach on Changed(R(t1))', ({ w, spawn }) => {
    const Changed = createChanged();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1, { w: 1 }), R(t2, { w: 2 }));
    for (let i = 0; i < 2; i++) w.query(Changed(R(t1)));
    (a as any).set(R(t1), { w: 5 });
    let got: any = 'not called';
    w.query(Changed(R(t1))).readEach((state: any[]) => { got = state[0]?.w; });
    if (got !== 5) return `readEach(Changed(R(t1))) after a.set(R(t1), {w:5}) with R(t2,{w:2}) present: expected state[0].w === 5, got ${JSON.stringify(got)}`;
});
scenario('updateEach writes only the tracked target', ({ w, spawn }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a');
    for (let i = 0; i < 2; i++) w.query(Added(R(t2)));
    a.add(R(t1, { w: 10 }), R(t2, { w: 20 }));
    w.query(Added(R(t2))).updateEach((state: any[]) => { state[0].w = 99; });
    const g1 = (a as any).get(R(t1)), g2 = (a as any).get(R(t2));
    if (g2?.w !== 99) return `after updateEach setting state[0].w = 99 on Added(R(t2)): a.get(R(t2)).w expected 99, got ${JSON.stringify(g2)}`;
    if (g1?.w !== 10) return `after updateEach on Added(R(t2)): a.get(R(t1)).w must stay 10, got ${JSON.stringify(g1)}`;
});
scenario('exclusive relation', ({ w, spawn }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), a = spawn('a');
    for (let i = 0; i < 2; i++) w.query(Added(RE(t1)));
    a.add(RE(t1, { w: 4 }));
    let got: any = 'not called';
    w.query(Added(RE(t1))).readEach((state: any[]) => { got = state[0]?.w; });
    if (got !== 4) return `readEach(Added(RE(t1))) on an exclusive relation: expected state[0].w === 4, got ${JSON.stringify(got)}`;
});
finish();
