source /guard/probes/lib.sh
run_guard R6 <<'TS'
describe('R6', () => {
    it('Or accepts predicates (union), reacts to set', () => {
        const P1 = cp([Position], ([p]: any) => p.x > 5);
        const P2 = cp([Velocity], ([v]: any) => v.vx > 5);
        nm(world.spawn(Position({ x: 10, y: 0 })), 'a');
        nm(world.spawn(Velocity({ vx: 10, vy: 0 })), 'b');
        const c = nm(world.spawn(Position({ x: 1, y: 0 }), Velocity({ vx: 1, vy: 0 })), 'c');
        nm(world.spawn(), 'd');
        expect(L(world.query(Or(P1, P2))), 'query(Or(P1,P2)) expected a,b (P1 or P2 true)').toBe('a,b');
        c.set(Velocity, { vx: 9, vy: 0 });
        expect(L(world.query(Or(P1, P2))), 'after c.set(Velocity,{vx:9}) query(Or(P1,P2)) expected a,b,c').toBe('a,b,c');
        c.set(Velocity, { vx: 0, vy: 0 });
        expect(L(world.query(Or(P1, P2))), 'after c.set(Velocity,{vx:0}) expected a,b').toBe('a,b');
    });
    it('Or mixes predicates with plain traits', () => {
        const P1 = cp([Position], ([p]: any) => p.x > 5);
        nm(world.spawn(Position({ x: 10, y: 0 })), 'a');
        nm(world.spawn(Position({ x: 1, y: 0 })), 'b');
        nm(world.spawn(Foo), 'c');
        nm(world.spawn(), 'd');
        expect(L(world.query(Or(P1, Foo))), 'query(Or(P1, Foo)) expected a (P1 true) and c (has Foo)').toBe('a,c');
    });
});
TS
