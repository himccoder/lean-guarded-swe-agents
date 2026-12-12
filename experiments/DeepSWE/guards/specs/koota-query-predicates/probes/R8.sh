source /guard/probes/lib.sh
run_guard R8 <<'TS'
describe('R8', () => {
    it('Removed(predicate): entities whose predicate transitioned to false', () => {
        const Removed = createRemoved();
        const P = cp([Position, Velocity], ([p, v]: any) => p.x > 5 && v.vx > 0);
        const a = nm(world.spawn(Position({ x: 10, y: 0 }), Velocity({ vx: 1, vy: 0 })), 'a');
        const b = nm(world.spawn(Position({ x: 1, y: 0 }), Velocity({ vx: 1, vy: 0 })), 'b');
        const c = nm(world.spawn(Position({ x: 10, y: 0 }), Velocity({ vx: 1, vy: 0 })), 'c');
        expect(L(world.query(Removed(P))), 'initial query(Removed(P)): nothing has transitioned to false').toBe('(none)');
        a.set(Position, { x: 1, y: 0 });
        expect(L(world.query(Removed(P))), 'a went true->false via set: Removed(P) expected a').toBe('a');
        expect(L(world.query(Removed(P))), 'drained: expected none').toBe('(none)');
        b.set(Position, { x: 2, y: 0 });
        expect(L(world.query(Removed(P))), 'b was already false: expected none').toBe('(none)');
        c.remove(Velocity);
        expect(L(world.query(Removed(P))), 'c lost a dependency (true->false): expected c').toBe('c');
        a.set(Position, { x: 10, y: 0 });
        expect(L(world.query(Removed(P))), 'a went false->true: Removed expected none').toBe('(none)');
        a.set(Position, { x: 20, y: 0 });
        expect(L(world.query(Removed(P))), 'a stays true: expected none').toBe('(none)');
        a.set(Position, { x: 0, y: 0 });
        expect(L(world.query(Removed(P))), 'a true->false again: expected a').toBe('a');
    });
});
TS
