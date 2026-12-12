import { kea, resetContext } from '../../src'
const { probe, fail, eq, sel } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const calls = { a1: 0, a2: 0, b: 0 }
  const makeKeyed = (prefix) =>
    kea({
      key: (p) => p.id,
      path: (k) => ['guard', 'r12', prefix, k],
      actions: { setName: (name) => ({ name }), setAge: (age) => ({ age }) },
      reducers: {
        user: [{ name: 'ann', age: 3 }, { setName: (s, { name }) => ({ ...s, name }), setAge: (s, { age }) => ({ ...s, age }) }],
      },
      selectors: ({ selectors, props }) => ({
        // same local name "who" in both logics, but different leaves
        who: [
          () => [selectors.user],
          (user) => (calls[prefix === 'a' ? 'a' + props.id : 'b']++, prefix === 'a' ? user.name : user.age),
        ],
      }),
    })
  const A = makeKeyed('a')
  const B = makeKeyed('b')
  const a1 = A({ id: 1 })
  const a2 = A({ id: 2 })
  const b1 = B({ id: 1 })
  ;[a1, a2, b1].forEach((l) => l.mount())
  const reads = () => [a1.values.who, a2.values.who, b1.values.who]
  eq(reads(), ['ann', 'ann', 3], 'initial values of "who"')
  eq(sel(a1, 'who').dependencies, ['user.name'], 'a1: dependencies of who')
  eq(sel(a2, 'who').dependencies, ['user.name'], 'a2: dependencies of who')
  eq(sel(b1, 'who').dependencies, ['user.age'], 'b1: dependencies of who (same local name "who" as in logic A, different leaf)')
  const before = { ...calls }
  a1.actions.setName('bob')
  eq(reads(), ['bob', 'ann', 3], 'values after a1.setName("bob")')
  eq([calls.a1 - before.a1, calls.a2 - before.a2, calls.b - before.b], [1, 0, 0], 're-evaluations of who in (a1, a2, b1) after a1.setName')
  eq(sel(a1, 'who').evaluations, calls.a1, 'a1 who.evaluations')
  eq(sel(a2, 'who').evaluations, calls.a2, 'a2 who.evaluations')
  eq(sel(b1, 'who').evaluations, calls.b, 'b1 who.evaluations')
  b1.actions.setAge(9)
  eq(reads(), ['bob', 'ann', 9], 'values after b1.setAge(9)')
  eq([calls.a1 - before.a1, calls.a2 - before.a2, calls.b - before.b], [1, 0, 1], 'total re-evaluations after both actions')
  eq(sel(a1, 'who').dirtyCause, 'user.name', 'a1 who.dirtyCause')
  eq(sel(b1, 'who').dirtyCause, 'user.age', 'b1 who.dirtyCause')
})
