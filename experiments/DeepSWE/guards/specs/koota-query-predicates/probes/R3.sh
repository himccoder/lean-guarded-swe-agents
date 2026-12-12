source /guard/probes/lib.sh
run_guard R3 <<'TS'
describe('R3', () => {
    it('tags and relations as dependencies throw; data traits do not', () => {
        const Tag = trait();
        const Rel = relation();
        const parent = world.spawn();
        expect(() => cp([Position], () => true), 'createPredicate([Position], fn) with a data trait must not throw').not.toThrow();
        expect(() => cp([Position, Velocity], () => true), 'two data traits must not throw').not.toThrow();
        expect(() => cp([Tag], () => true), 'createPredicate([Tag], fn) with a tag trait must throw').toThrow();
        expect(() => cp([Position, Tag], () => true), 'createPredicate([Position, Tag], fn): tag among deps must throw').toThrow();
        expect(() => cp([Rel], () => true), 'createPredicate([Rel], fn) with a relation must throw').toThrow();
        expect(() => cp([Position, Rel], () => true), 'relation among deps must throw').toThrow();
        expect(() => cp([Rel(parent)], () => true), 'relation pair as dep must throw').toThrow();
    });
});
TS
