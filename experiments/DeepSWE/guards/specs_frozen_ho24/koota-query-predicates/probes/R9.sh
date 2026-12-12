source /guard/probes/lib.sh
run_guard R9 <<'TS'
describe('R9', () => {
    it('Changed(predicate): any truthiness transition, not value changes that keep the truthiness', () => {
        const Changed = createChanged();
        const P = cp([Position, Velocity], ([p, v]: any) => p.x > 5 && v.vx > 0);
        const a = nm(world.spawn(Position({ x: 1, y: 0 }), Velocity({ vx: 1, vy: 0 })), 'a');
        const c = nm(world.spawn(Position({ x: 10, y: 0 }), Velocity({ vx: 1, vy: 0 })), 'c');
        world.query(Changed(P)); // register; transitions are counted from here on
        world.query(Changed(P));
        a.set(Position, { x: 10, y: 0 });
        expect(L(world.query(Changed(P))), 'a false->true: Changed(P) expected a').toBe('a');
        expect(L(world.query(Changed(P))), 'drained: expected none').toBe('(none)');
        a.set(Position, { x: 20, y: 0 });
        expect(L(world.query(Changed(P))), 'a true->true (x 10->20): not a truthiness transition, expected none').toBe('(none)');
        a.set(Position, { x: 1, y: 0 });
        expect(L(world.query(Changed(P))), 'a true->false: expected a').toBe('a');
        a.set(Position, { x: 2, y: 0 });
        expect(L(world.query(Changed(P))), 'a false->false: expected none').toBe('(none)');
        c.remove(Velocity);
        expect(L(world.query(Changed(P))), 'c lost a dependency (true->false): expected c').toBe('c');
        const d = nm(world.spawn(Position({ x: 10, y: 0 }), Velocity({ vx: 1, vy: 0 })), 'd');
        expect(L(world.query(Changed(P))), 'd spawned satisfying (nonexistent->true): expected d').toBe('d');
        expect(d).toBeDefined();
    });
});
TS
