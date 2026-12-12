import { Maybe, Result, noinfo } from './support';

const cases: [string, any][] = [
  ['Just(5)', Maybe.just(5)],
  ['Nothing', Maybe.nothing()],
  ['Ok(5)', Result.ok(5)],
  ['Err("e")', Result.err('e')],
];

for (const [label, value] of cases) {
  test(`${label} is iterable`, () => {
    if (typeof value[Symbol.iterator] !== 'function')
      throw new Error(`${label}[Symbol.iterator] is not a function (expected Maybe and Result to implement [Symbol.iterator])`);
    const it = value[Symbol.iterator]();
    if (!it || typeof it.next !== 'function') throw new Error(`${label}[Symbol.iterator]() did not return an iterator`);
    let n = 0;
    for (const _ of value) {
      if (++n > 100) break;
    }
    if (n > 100) throw new Error(`iterating ${label} did not terminate within 100 steps`);
  });
}
