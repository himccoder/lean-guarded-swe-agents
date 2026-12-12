source /guard/probes/lib.sh
run_guard R11 <<'TS'
const setup = () => {
    const P = cp([Velocity], ([v]: any) => v.vx > 5);
    const log: string[] = [];
    world.query(P);
    world.onQueryAdd([P], (e: any) => log.push('add:' + names.get(e)));
    world.onQueryRemove([P], (e: any) => log.push('remove:' + names.get(e)));
    return { P, log };
};
const check = (log: string[], expectedEvents: number, what: string) => {
    const lastCb = log.map((l) => l.startsWith('cb:')).lastIndexOf(true);
    const early = log.slice(0, lastCb).filter((l) => !l.startsWith('cb:'));
    expect(early.length === 0, `${what}: predicate re-evaluation must be deferred until updateEach iteration ends, but membership events fired inside the iteration: ${log.join(' ')}`).toBe(true);
    expect(log.filter((l) => !l.startsWith('cb:')).length, `${what}: after iteration, expected ${expectedEvents} membership events; log: ${log.join(' ')}`).toBe(expectedEvents);
};
describe('R11', () => {
    it('set on a dependency inside updateEach defers re-evaluation (enter)', () => {
        const { P, log } = setup();
        const es = ['a', 'b', 'c'].map((n) => nm(world.spawn(Position({ x: 1, y: 0 }), Velocity({ vx: 0, vy: 0 })), n));
        world.query(Position).updateEach(([p]: any, e: any) => {
            e.set(Velocity, { vx: 9, vy: 0 });
            log.push('cb:' + names.get(e));
        });
        const res = world.query(P);
        expect(L(res), 'after the iteration all three entities satisfy P (vx=9>5)').toBe('a,b,c');
        check(log, 3, 'set in updateEach');
        expect(es.length).toBe(3);
    });
    it('add of a dependency inside updateEach defers re-evaluation', () => {
        const { P, log } = setup();
        ['a', 'b'].forEach((n) => nm(world.spawn(Position({ x: 1, y: 0 })), n));
        world.query(Position).updateEach(([p]: any, e: any) => {
            e.add(Velocity({ vx: 9, vy: 0 }));
            log.push('cb:' + names.get(e));
        });
        expect(L(world.query(P)), 'after iteration a,b satisfy P').toBe('a,b');
        check(log, 2, 'add in updateEach');
    });
    it('leaving the predicate inside updateEach is deferred too', () => {
        const { P, log } = setup();
        ['a', 'b'].forEach((n) => nm(world.spawn(Position({ x: 1, y: 0 }), Velocity({ vx: 9, vy: 0 })), n));
        log.length = 0;
        world.query(Position).updateEach(([p]: any, e: any) => {
            e.set(Velocity, { vx: 0, vy: 0 });
            log.push('cb:' + names.get(e));
        });
        expect(L(world.query(P)), 'after iteration none satisfy P').toBe('(none)');
        check(log, 2, 'leave in updateEach');
    });
});
TS
