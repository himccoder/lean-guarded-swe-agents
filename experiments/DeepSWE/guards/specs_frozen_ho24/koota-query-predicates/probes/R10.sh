source /guard/probes/lib.sh
run_guard R10 <<'TS'
describe('R10', () => {
    it('predicates add no data to the updateEach/readEach tuple', () => {
        const Added = createAdded();
        const P = cp([Position, Velocity], ([p, v]: any) => p.x > 5 && v.vx > 0);
        world.spawn(Position({ x: 10, y: 0 }), Velocity({ vx: 1, vy: 0 }));
        const shape = (q: any, mode: 'readEach' | 'updateEach') => {
            const out: any[] = [];
            q[mode]((s: any) => out.push(s.length));
            return out.join('|');
        };
        for (const mode of ['readEach', 'updateEach'] as const) {
            expect(shape(world.query(Position, P), mode), `query(Position, P).${mode} tuple length expected 1 ([Position] only)`).toBe('1');
            expect(shape(world.query(P, Position), mode), `query(P, Position).${mode} tuple length expected 1`).toBe('1');
            expect(shape(world.query(P), mode), `query(P).${mode} tuple length expected 0`).toBe('0');
            expect(shape(world.query(Velocity, P), mode), `query(Velocity, P).${mode} tuple length expected 1 (Velocity only)`).toBe('1');
        }
        expect(shape(world.query(Position, Not(P)), 'readEach'), 'no entities match: no callbacks').toBe('');
        world.query(Position, Added(P)); // register, then add a fresh entity so the result is non-empty under any reading
        world.spawn(Position({ x: 30, y: 0 }), Velocity({ vx: 1, vy: 0 }));
        const lens: number[] = [];
        world.query(Position, Added(P)).readEach((s: any) => lens.push(s.length));
        expect(lens.length > 0 && lens.every((n) => n === 1), 'query(Position, Added(P)).readEach tuple lengths expected all 1, got [' + lens.join(',') + ']').toBe(true);
        let first: any = null;
        world.query(Velocity, P).readEach(([v]: any) => (first = v));
        expect(first && first.vx === 1, 'query(Velocity, P) tuple[0] should be the Velocity data {vx:1}, got ' + JSON.stringify(first)).toBe(true);
    });
});
TS
