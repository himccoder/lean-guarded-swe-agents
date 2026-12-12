// R7 (ambiguous, recommended reading = net cancel): the opposite halves of the cancellation also vanish.
import { scenario, finish, createAdded, createRemoved, relation } from './lib.mts';
const R = relation({ store: { w: 0 } });

scenario('add then remove: Removed does not fire', ({ w, spawn, sameSet }) => {
    const Removed = createRemoved();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a', R(t2));
    for (let i = 0; i < 2; i++) w.query(Removed(R(t1)));
    a.add(R(t1));
    a.remove(R(t1));
    const m = sameSet(w.query(Removed(R(t1))), []);
    if (m) return `Removed(R(t1)) after a.add(R(t1)) then a.remove(R(t1)) in one window (net no change, events cancel): ${m}`;
});
scenario('remove then add: Added does not fire', ({ w, spawn, sameSet }) => {
    const Added = createAdded();
    const t1 = spawn('t1'), t2 = spawn('t2'), a = spawn('a', R(t1), R(t2));
    for (let i = 0; i < 2; i++) w.query(Added(R(t1)));
    a.remove(R(t1));
    a.add(R(t1));
    const m = sameSet(w.query(Added(R(t1))), []);
    if (m) return `Added(R(t1)) after a.remove(R(t1)) then a.add(R(t1)) in one window (net no change, events cancel): ${m}`;
});
finish();
