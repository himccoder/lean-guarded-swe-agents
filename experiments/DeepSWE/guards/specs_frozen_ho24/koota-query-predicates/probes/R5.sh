source /guard/probes/lib.sh
run_guard R5 <<'TS'
describe('R5', () => {
    it('Not(predicate) matches entities missing any dependency or where predicate is false', () => {
        const P = cp([Position, Velocity], ([p, v]: any) => p.x > 5 && v.vx > 0);
        const none = nm(world.spawn(), 'none');
        nm(world.spawn(Position({ x: 10, y: 0 })), 'onlyPos');
        nm(world.spawn(Velocity({ vx: 5, vy: 0 })), 'onlyVel');
        nm(world.spawn(Position({ x: 1, y: 0 }), Velocity({ vx: 5, vy: 0 })), 'false');
        nm(world.spawn(Position({ x: 10, y: 0 }), Velocity({ vx: 5, vy: 0 })), 'true');
        expect(L(world.query(P)), 'query(P) expected only "true"').toBe('true');
        expect(L(world.query(Not(P))), 'query(Not(P)) expected none,onlyPos,onlyVel,false (missing any dependency OR predicate false)').toBe('false,none,onlyPos,onlyVel');
        expect(none).toBeDefined();
    });
    it('Not(predicate) stays up to date after set/add/remove', () => {
        const P = cp([Position], ([p]: any) => p.x > 5);
        const e = nm(world.spawn(Position({ x: 1, y: 0 })), 'e');
        expect(L(world.query(Not(P))), 'x=1 -> Not(P) matches e').toBe('e');
        e.set(Position, { x: 9, y: 0 });
        expect(L(world.query(Not(P))), 'after set x=9 -> Not(P) no longer matches e').toBe('(none)');
        e.set(Position, { x: 0, y: 0 });
        expect(L(world.query(Not(P))), 'after set x=0 -> Not(P) matches e').toBe('e');
        e.set(Position, { x: 9, y: 0 });
        e.remove(Position);
        expect(L(world.query(Not(P))), 'after removing the dependency -> Not(P) matches e').toBe('e');
        expect(L(world.query(Foo, Not(P))), 'query(Foo, Not(P)) with e lacking Foo -> none').toBe('(none)');
        e.add(Foo);
        expect(L(world.query(Foo, Not(P))), 'query(Foo, Not(P)) with e having Foo and no Position -> e').toBe('e');
    });
});
TS
