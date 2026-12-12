import { kea, resetContext } from '../../src'
const { probe, fail, eq } = require('./zz_guard_lib')
const NEEDLE = '[KEA] Circular dependency detected'

function buildAndMount(selectorsFn) {
  resetContext({ atomicSelectors: true })
  const wrapper = kea({
    path: () => ['guard', 'r8'],
    reducers: { n: [1, {}] },
    selectors: selectorsFn,
  })
  const logic = wrapper.build()
  logic.mount()
  return logic
}
probe(async () => {
  const cycles = {
    'self-cycle a -> a': ({ selectors }) => ({ a: [() => [selectors.a], (a) => a] }),
    'two-cycle a -> b -> a': ({ selectors }) => ({
      a: [() => [selectors.b], (b) => b],
      b: [() => [selectors.a], (a) => a],
    }),
    'three-cycle a -> b -> c -> a (with an acyclic selector d next to it)': ({ selectors }) => ({
      d: [() => [selectors.n], (n) => n],
      a: [() => [selectors.b], (b) => b],
      b: [() => [selectors.c], (c) => c],
      c: [() => [selectors.a], (a) => a],
    }),
  }
  for (const [label, fn] of Object.entries(cycles)) {
    let err = null
    try {
      buildAndMount(fn)
    } catch (e) {
      err = e
    }
    if (!err) fail(`${label}: building and mounting the logic must throw an error containing "${NEEDLE}", but nothing was thrown`)
    if (!String(err && err.message).includes(NEEDLE)) {
      fail(`${label}: error must contain "${NEEDLE}"; observed message: ${String(err && err.message).slice(0, 200)}`)
    }
  }
  // a diamond is not a cycle
  let logic
  try {
    logic = buildAndMount(({ selectors }) => ({
      top: [() => [selectors.n], (n) => n + 1],
      left: [() => [selectors.top], (t) => t + 1],
      right: [() => [selectors.top], (t) => t * 2],
      join: [() => [selectors.left, selectors.right], (l, r) => l + r],
    }))
  } catch (e) {
    fail(`an acyclic diamond of selectors (top -> left, right -> join) must build and mount, but it threw: ${String(e && e.message).slice(0, 200)}`)
  }
  eq(logic.values.join, 7, 'value of join in the acyclic diamond (n=1: top=2, left=3, right=4, join=3+4)')
})
