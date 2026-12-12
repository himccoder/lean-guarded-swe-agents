// Shared helpers for guard probes. Violations exit 42; clean exit 0; anything else is "no information".
import * as K from '/app/packages/core/src/index';
export { K };
export const { createWorld, createAdded, createRemoved, createChanged, relation, trait, createQuery, Or, Not } = K as any;

const failures: string[] = [];
export function check(name: string, fn: () => string | void | true) {
    try {
        const r = fn();
        if (typeof r === 'string') failures.push(`${name}: ${r}`);
    } catch (e: any) {
        failures.push(`${name}: threw ${String(e?.message ?? e).split('\n')[0].slice(0, 140)}`);
    }
}
export function finish() {
    if (failures.length === 0) process.exit(0);
    for (const f of failures.slice(0, 5)) console.log(f);
    if (failures.length > 5) console.log(`(+${failures.length - 5} more violations)`);
    process.exit(42);
}

export function env() {
    const w = createWorld();
    w.init();
    const names = new Map<any, string>();
    const spawn = (name: string, ...traits: any[]) => {
        const e = w.spawn(...traits);
        names.set(e, name);
        return e;
    };
    const label = (e: any) => names.get(e) ?? String(e);
    // Compare a query result to an expected set of entities (order-insensitive).
    const sameSet = (res: any, expected: any[]): string | undefined => {
        const got = Array.from(res as any[]);
        const ok = got.length === expected.length && expected.every((e) => got.includes(e));
        if (ok) return undefined;
        return `expected [${expected.map(label).join(',')}] got [${got.map(label).join(',')}]`;
    };
    return { w, spawn, label, sameSet };
}

// Run one scenario in a fresh world (destroyed afterwards). Return a string to report a violation.
export function scenario(name: string, fn: (e: ReturnType<typeof env>) => string | void | undefined) {
    check(name, () => {
        const e = env();
        try {
            return fn(e);
        } finally {
            try { e.w.destroy(); } catch {}
        }
    });
}
