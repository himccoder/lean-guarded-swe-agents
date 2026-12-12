import { beforeEach, describe, expect, it } from 'vitest';
import * as K from '../src';
const { createWorld, trait, relation, Not, Or, createAdded, createChanged, createRemoved } = K as any;
const cp = (deps: any[], fn: any): any => {
    const f = (K as any).createPredicate;
    if (typeof f !== 'function') throw new Error('createPredicate is not exported from the koota core package');
    return f(deps, fn);
};
const world: any = createWorld();
world.init();
const names = new Map<number, string>();
beforeEach(() => {
    world.reset();
    names.clear();
});
const nm = (e: any, n: string) => {
    names.set(e, n);
    return e;
};
const L = (r: any): string =>
    [...r].map((e: any) => names.get(e) ?? String(e)).sort().join(',') || '(none)';
const Position = trait({ x: 0, y: 0 });
const Velocity = trait({ vx: 0, vy: 0 });
const Foo = trait();
