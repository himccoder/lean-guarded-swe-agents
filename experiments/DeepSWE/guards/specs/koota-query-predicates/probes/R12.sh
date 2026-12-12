source /guard/probes/lib.sh
run_guard R12 <<'TS'
describe('R12', () => {
    it('predicates compose with relation pairs', () => {
        const ChildOf = relation();
        const p1 = world.spawn();
        const p2 = world.spawn();
        const P = cp([Position], ([p]: any) => p.x > 5);
        const c1 = nm(world.spawn(ChildOf(p1), Position({ x: 10, y: 0 })), 'c1');
        const c2 = nm(world.spawn(ChildOf(p1), Position({ x: 1, y: 0 })), 'c2');
        nm(world.spawn(ChildOf(p2), Position({ x: 10, y: 0 })), 'c3');
        nm(world.spawn(Position({ x: 10, y: 0 })), 'n');
        expect(L(world.query(ChildOf(p1), P)), 'query(ChildOf(p1), P): children of p1 with x>5 expected c1').toBe('c1');
        expect(L(world.query(ChildOf(p1), Not(P))), 'query(ChildOf(p1), Not(P)) expected c2').toBe('c2');
        expect(L(world.query(ChildOf(p2), P)), 'query(ChildOf(p2), P) expected c3').toBe('c3');
        c2.set(Position, { x: 10, y: 0 });
        expect(L(world.query(ChildOf(p1), P)), 'after c2.set x=10: query(ChildOf(p1), P) expected c1,c2').toBe('c1,c2');
        expect(L(world.query(ChildOf(p1), Not(P))), 'after c2.set x=10: Not(P) expected none').toBe('(none)');
        c1.remove(ChildOf(p1));
        c1.add(ChildOf(p2));
        expect(L(world.query(ChildOf(p1), P)), 'c1 moved to p2: query(ChildOf(p1), P) expected c2').toBe('c2');
        expect(L(world.query(ChildOf(p2), P)), 'query(ChildOf(p2), P) expected c1,c3').toBe('c1,c3');
        expect(L(world.query(ChildOf(p1), Position, P)), 'query(ChildOf(p1), Position, P) expected c2').toBe('c2');
    });
    it('Added(predicate) composes with a relation pair', () => {
        const ChildOf = relation();
        const Added = createAdded();
        const p1 = world.spawn();
        const p2 = world.spawn();
        const P = cp([Position], ([p]: any) => p.x > 5);
        const c2 = nm(world.spawn(ChildOf(p1), Position({ x: 1, y: 0 })), 'c2');
        const c3 = nm(world.spawn(ChildOf(p2), Position({ x: 1, y: 0 })), 'c3');
        world.query(ChildOf(p1), Added(P));
        c2.set(Position, { x: 10, y: 0 });
        c3.set(Position, { x: 10, y: 0 });
        expect(L(world.query(ChildOf(p1), Added(P))), 'query(ChildOf(p1), Added(P)): c2 newly satisfies and is a child of p1; c3 is a child of p2 -> expected c2').toBe('c2');
    });
});
TS
