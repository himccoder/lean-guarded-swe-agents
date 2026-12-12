source /guard/probes/lib.sh
run_guard R7 <<'TS'
describe('R7', () => {
    it('Added(predicate): entities that newly satisfy the predicate, drained per read', () => {
        const Added = createAdded();
        const P = cp([Position], ([p]: any) => p.x > 5);
        const a = nm(world.spawn(Position({ x: 1, y: 0 })), 'a');
        expect(L(world.query(Added(P))), 'initial query(Added(P)), nothing satisfies yet').toBe('(none)');
        a.set(Position, { x: 10, y: 0 });
        expect(L(world.query(Added(P))), 'a went false->true: Added(P) expected a').toBe('a');
        expect(L(world.query(Added(P))), 'Added(P) is drained: second read expected none').toBe('(none)');
        a.set(Position, { x: 20, y: 0 });
        expect(L(world.query(Added(P))), 'a stayed true (x 10 -> 20): not newly satisfying, expected none').toBe('(none)');
        a.set(Position, { x: 1, y: 0 });
        expect(L(world.query(Added(P))), 'a went true->false: Added(P) expected none').toBe('(none)');
        a.set(Position, { x: 30, y: 0 });
        expect(L(world.query(Added(P))), 'a went false->true again: expected a').toBe('a');
        nm(world.spawn(Position({ x: 50, y: 0 })), 'b');
        expect(L(world.query(Added(P))), 'b spawned already satisfying: expected b').toBe('b');
    });
    it('Added(predicate) triggered by adding a dependency; independent predicates sharing one Added; combined with trait', () => {
        const Added = createAdded();
        const P = cp([Position, Velocity], ([p, v]: any) => p.x > 5 && v.vx > 0);
        const Q = cp([Position, Velocity], ([p, v]: any) => p.x > 5 && v.vx > 100);
        expect(L(world.query(Added(P))), 'init P').toBe('(none)');
        expect(L(world.query(Added(Q))), 'init Q').toBe('(none)');
        const e = nm(world.spawn(Position({ x: 10, y: 0 })), 'e');
        expect(L(world.query(Added(P))), 'e lacks Velocity: none').toBe('(none)');
        e.add(Velocity({ vx: 1, vy: 0 }));
        expect(L(world.query(Added(Q))), 'Added(Q) (vx>100) with the same Added factory and same deps as P must not report e').toBe('(none)');
        expect(L(world.query(Added(P))), 'after e.add(Velocity({vx:1})) predicate P becomes true: Added(P) expected e').toBe('e');
        const R = cp([Position], ([p]: any) => p.x > 5);
        world.query(Foo, Added(R)); // register
        const f = nm(world.spawn(Position({ x: 1, y: 0 }), Foo), 'f');
        const g = nm(world.spawn(Position({ x: 1, y: 0 })), 'g');
        world.query(Foo, Added(R));
        f.set(Position, { x: 9, y: 0 });
        g.set(Position, { x: 9, y: 0 });
        expect(L(world.query(Foo, Added(R))), 'query(Foo, Added(R)): f has Foo and newly satisfies R; g lacks Foo -> expected f').toBe('f');
    });
    it('Added(predicate) includes entities that already satisfy it when first queried (like Added(trait))', () => {
        const Added = createAdded();
        const P = cp([Position], ([p]: any) => p.x > 5);
        nm(world.spawn(Position({ x: 10, y: 0 })), 'a');
        nm(world.spawn(Position({ x: 1, y: 0 })), 'b');
        expect(L(world.query(Added(P))), 'first query(Added(P)) with a satisfying, b not: nothing was in the previous (empty) result, expected a').toBe('a');
        expect(L(world.query(Added(P))), 'second read drained').toBe('(none)');
    });
});
TS
