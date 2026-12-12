import { maybe, result, need, just, nothing, ok, err, show } from './support';

// Instrumented iterables: every call to next() is counted, whichever way the iterable is built.
function customIterable(items: any[]) {
  const st = { nextCalls: 0 };
  const iterable = { [Symbol.iterator]() { let i = 0; return { next() { st.nextCalls++; return i < items.length ? { done: false, value: items[i++] } : { done: true, value: undefined }; } }; } };
  return { iterable, st };
}
function generatorIterable(items: any[]) {
  const st = { nextCalls: 0 };
  function* g() { for (const x of items) { st.nextCalls++; yield x; } }
  return { iterable: { [Symbol.iterator]: () => g() }, st };
}
const builders: [string, (items: any[]) => { iterable: Iterable<any>; st: { nextCalls: number } }][] = [
  ['custom iterator', customIterable],
  ['generator', generatorIterable],
];

const mods = [
  { name: 'maybe', ns: maybe, good: (v: any) => just(v), bad: () => nothing() },
  { name: 'result', ns: result, good: (v: any) => ok(v), bad: () => err('stop') },
];
const N = 6;
for (const m of mods) {
  for (const [bn, build] of builders) {
    for (const k of [0, 2, 4]) {
      test(`${m.name}.sequence over ${bn}, failure at index ${k}: stops pulling right after it`, () => {
        const items = Array.from({ length: N }, (_, i) => (i === k ? m.bad() : m.good(i)));
        const { iterable, st } = build(items);
        const r = need(m.ns, m.name, 'sequence')(iterable);
        if (!(m.name === 'maybe' ? r?.isNothing : r?.isErr)) throw new Error(`${m.name}.sequence with a failure at index ${k} expected a failure, got ${show(r)}`);
        if (st.nextCalls !== k + 1) throw new Error(`${m.name}.sequence over a ${bn} with the first failure at index ${k}: expected the iterator to be advanced ${k + 1} times (stop immediately after the first failure), it was advanced ${st.nextCalls} times`);
      });
      for (const curried of [false, true]) {
        test(`${m.name}.traverse${curried ? '(fn)(items)' : '(items, fn)'} over ${bn}, failure at index ${k}: stops pulling and stops calling fn`, () => {
          const { iterable, st } = build(Array.from({ length: N }, (_, i) => i));
          let calls = 0;
          const fn = (x: number) => { calls++; return x === k ? m.bad() : m.good(x); };
          const trav = need(m.ns, m.name, 'traverse');
          const r = curried ? trav(fn)(iterable) : trav(iterable, fn);
          if (!(m.name === 'maybe' ? r?.isNothing : r?.isErr)) throw new Error(`${m.name}.traverse with fn failing at item ${k} expected a failure, got ${show(r)}`);
          if (st.nextCalls !== k + 1 || calls !== k + 1) throw new Error(`${m.name}.traverse over a ${bn}, fn failing at index ${k}: expected ${k + 1} iterator advances and ${k + 1} fn calls, got ${st.nextCalls} advances and ${calls} fn calls`);
        });
      }
    }
  }
}
