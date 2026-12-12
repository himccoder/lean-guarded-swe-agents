// R4: exclusive replacement produces both a pair-level removal (old target) and addition (new target).
import { scenario, finish, createAdded, createRemoved, relation } from './lib.mts';
const R = relation({ exclusive: true });

scenario('exclusive replace', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2');
    const a = spawn('a', R(t1));
    const prime = () => { for (const m of [Added(R(t1)), Removed(R(t1)), Added(R(t2)), Removed(R(t2)), Added(R('*')), Removed(R('*'))]) w.query(m); };
    prime(); prime();
    a.add(R(t2)); // replaces R(t1)
    let m = sameSet(w.query(Removed(R(t1))), [a]);
    if (m) return `Removed(R(t1)) after exclusive replace R(t1)->R(t2): ${m}`;
    m = sameSet(w.query(Added(R(t2))), [a]);
    if (m) return `Added(R(t2)) after exclusive replace R(t1)->R(t2): ${m}`;
    m = sameSet(w.query(Added(R(t1))), []);
    if (m) return `Added(R(t1)) after exclusive replace R(t1)->R(t2): ${m}`;
    m = sameSet(w.query(Removed(R(t2))), []);
    if (m) return `Removed(R(t2)) after exclusive replace R(t1)->R(t2): ${m}`;
    m = sameSet(w.query(Added(R('*'))), [a]);
    if (m) return `Added(R('*')) after exclusive replace: ${m}`;
    m = sameSet(w.query(Removed(R('*'))), [a]);
    if (m) return `Removed(R('*')) after exclusive replace: ${m}`;
});
scenario('exclusive first assignment has no removal', ({ w, spawn, sameSet }) => {
    const Added = createAdded(), Removed = createRemoved();
    const t1 = spawn('t1'), a = spawn('a');
    for (let i = 0; i < 2; i++) { w.query(Added(R(t1))); w.query(Removed(R(t1))); }
    a.add(R(t1));
    let m = sameSet(w.query(Added(R(t1))), [a]);
    if (m) return `Added(R(t1)) after first exclusive assignment: ${m}`;
    m = sameSet(w.query(Removed(R(t1))), []);
    if (m) return `Removed(R(t1)) after first exclusive assignment (nothing was removed): ${m}`;
});
finish();
