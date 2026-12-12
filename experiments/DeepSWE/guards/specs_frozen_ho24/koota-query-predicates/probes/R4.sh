source /guard/probes/lib.sh
run_guard R4 <<'TS'
describe('R4', () => {
    it('set on a dependency re-evaluates the predicate (query created before the change)', () => {
        const P = cp([Position], ([p]: any) => p.x > 5);
        const e = nm(world.spawn(Position({ x: 1, y: 0 })), 'e');
        expect(L(world.query(P)), 'x=1 -> not matching').toBe('(none)');
        e.set(Position, { x: 10, y: 0 });
        expect(L(world.query(P)), 'after e.set(Position,{x:10}) predicate x>5 should match e').toBe('e');
        e.set(Position, { x: 2, y: 0 });
        expect(L(world.query(P)), 'after e.set(Position,{x:2}) e should no longer match').toBe('(none)');
        e.set(Position, { x: 7, y: 0 });
        expect(L(world.query(P)), 'after e.set(Position,{x:7}) e should match again').toBe('e');
        nm(world.spawn(Position({ x: 9, y: 9 })), 'f');
        expect(L(world.query(P)), 'entity spawned satisfying after query exists should match').toBe('e,f');
    });
    it('add on a dependency re-evaluates the predicate; remove drops it; re-add matches again', () => {
        const P = cp([Position, Velocity], ([p, v]: any) => p.x > 5 && v.vx > 0);
        const e = nm(world.spawn(Position({ x: 10, y: 0 })), 'e');
        expect(L(world.query(P)), 'e lacks Velocity -> no match').toBe('(none)');
        e.add(Velocity({ vx: 1, vy: 0 }));
        expect(L(world.query(P)), 'after e.add(Velocity({vx:1})) predicate true -> e matches').toBe('e');
        e.set(Velocity, { vx: 0, vy: 0 });
        expect(L(world.query(P)), 'after e.set(Velocity,{vx:0}) e should not match').toBe('(none)');
        e.set(Velocity, { vx: 3, vy: 0 });
        expect(L(world.query(P)), 'after e.set(Velocity,{vx:3}) e matches').toBe('e');
        e.remove(Velocity);
        expect(L(world.query(P)), 'after removing a dependency e should not match').toBe('(none)');
        e.add(Velocity({ vx: 2, vy: 0 }));
        expect(L(world.query(P)), 'after re-adding Velocity({vx:2}) e matches again').toBe('e');
    });
});
TS
