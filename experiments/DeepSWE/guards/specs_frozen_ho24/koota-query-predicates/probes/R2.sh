source /guard/probes/lib.sh
run_guard R2 <<'TS'
describe('R2', () => {
    it('each createPredicate call returns a distinct instance that queries independently', () => {
        const P1 = cp([Position], ([p]: any) => p.x > 5);
        const P2 = cp([Position], ([p]: any) => p.x <= 5);
        const P3 = cp([Position], ([p]: any) => p.x > 5);
        expect(P1 !== P2 && P1 !== P3 && P2 !== P3, 'createPredicate called 3 times with the same deps must return 3 distinct instances').toBe(true);
        nm(world.spawn(Position({ x: 10, y: 0 })), 'a');
        nm(world.spawn(Position({ x: 1, y: 0 })), 'b');
        expect(L(world.query(P1)), 'query(P1) [x>5] expected a').toBe('a');
        expect(L(world.query(P2)), 'query(P2) [x<=5] with same deps as P1 expected b (queries must not be conflated)').toBe('b');
        expect(L(world.query(P3)), 'query(P3) [x>5] expected a').toBe('a');
        expect(L(world.query(Position)), 'plain query(Position) must still return a,b').toBe('a,b');
        expect(L(world.query(Position, P1)), 'query(Position, P1) expected a').toBe('a');
        expect(L(world.query(Position, P2)), 'query(Position, P2) expected b').toBe('b');
        expect(L(world.query(Position, Not(P1))), 'query(Position, Not(P1)) expected b').toBe('b');
        expect(L(world.query(P1, P2)), 'query(P1, P2) is a conjunction: expected none').toBe('(none)');
    });
});
TS
