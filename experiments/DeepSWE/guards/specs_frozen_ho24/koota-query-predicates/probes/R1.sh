source /guard/probes/lib.sh
run_guard R1 <<'TS'
describe('R1', () => {
    it('createPredicate(deps, fn) matches entities that have all deps and fn(dataArray) true; data in deps order', () => {
        const calls: any[] = [];
        const P = cp([Velocity, Position], (data: any) => {
            calls.push(data);
            return data[1].x > 5;
        });
        const a = nm(world.spawn(Position({ x: 10, y: 0 }), Velocity({ vx: 3, vy: 4 })), 'a');
        nm(world.spawn(Position({ x: 1, y: 0 }), Velocity({ vx: 1, vy: 1 })), 'b');
        nm(world.spawn(Position({ x: 10, y: 0 })), 'c'); // missing Velocity
        const res = world.query(P);
        expect(L(res), 'world.query(P) with deps [Velocity, Position] and fn data[1].x>5: expected entities a (x=10,vx=3); a=has both+true, b=has both+false, c=missing Velocity').toBe('a');
        expect(calls.length > 0, 'predicate fn was never called').toBe(true);
        for (const d of calls) {
            expect(Array.isArray(d), 'fn must receive ONE array of dep data; got ' + typeof d).toBe(true);
        }
        const call = calls.find((d) => d.length === 2 && d[0] && d[1] && d[0].vx === 3 && d[1].x === 10);
        expect(!!call, 'fn should be called with [VelocityData, PositionData] (deps order), e.g. [{vx:3,vy:4},{x:10,y:0}]; calls seen: ' + JSON.stringify(calls).slice(0, 200)).toBe(true);
        expect(a).toBeDefined();
    });
    it('single dependency receives a one-element array', () => {
        let seen: any = null;
        const P = cp([Position], (d: any) => {
            seen = d;
            return true;
        });
        world.spawn(Position({ x: 2, y: 3 }));
        expect(world.query(P).length).toBe(1);
        expect(Array.isArray(seen) && seen.length === 1 && seen[0].x === 2 && seen[0].y === 3, 'fn for deps [Position] should receive [{x:2,y:3}], got ' + JSON.stringify(seen)).toBe(true);
    });
});
TS
