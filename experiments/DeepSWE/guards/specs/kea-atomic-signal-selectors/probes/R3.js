import { kea, resetContext } from '../../src'
const { probe, fail, eq, sorted, sel } = require('./zz_guard_lib')

function track(label, logic, calls, name, expectedDeps, steps) {
  for (const [what, run, expectedValue, expectedCalls] of steps) {
    const before = calls[name]
    run()
    for (const k of Object.keys(calls)) logic.values[k]
    eq(logic.values[name], expectedValue, `${label}: value of ${name} after ${what}`)
    eq(calls[name] - before, expectedCalls, `${label}: re-evaluations of ${name} after ${what}`)
  }
  eq(sorted(sel(logic, name).dependencies), sorted(expectedDeps), `${label}: dependencies of ${name}`)
}

probe(async () => {
  // Map
  resetContext({ atomicSelectors: true })
  let calls = { mapA: 0, mapAB: 0 }
  let logic = kea({
    path: () => ['guard', 'r3', 'map'],
    actions: { mapSet: (key, value) => ({ key, value }) },
    reducers: {
      data: [
        new Map([['a', 1], ['b', 2]]),
        { mapSet: (s, { key, value }) => new Map(s).set(key, value) },
      ],
    },
    selectors: ({ selectors }) => ({
      mapA: [() => [selectors.data], (data) => (calls.mapA++, data.get('a'))],
      mapAB: [() => [selectors.data], (data) => (calls.mapAB++, data.get('a') + data.get('b'))],
    }),
  }).build()
  logic.mount()
  logic.values.mapA
  logic.values.mapAB
  track('Map', logic, calls, 'mapA', ['data.map:a'], [
    ['set key b', () => logic.actions.mapSet('b', 5), 1, 0],
    ['set key a', () => logic.actions.mapSet('a', 7), 7, 1],
  ])
  track('Map', logic, calls, 'mapAB', ['data.map:a', 'data.map:b'], [
    ['set key c', () => logic.actions.mapSet('c', 1), 12, 0],
    ['set key b', () => logic.actions.mapSet('b', 6), 13, 1],
  ])

  // Set
  resetContext({ atomicSelectors: true })
  calls = { hasA: 0 }
  logic = kea({
    path: () => ['guard', 'r3', 'set'],
    actions: { setAdd: (value) => ({ value }) },
    reducers: {
      tags: [new Set(['x']), { setAdd: (s, { value }) => new Set(s).add(value) }],
    },
    selectors: ({ selectors }) => ({
      hasA: [() => [selectors.tags], (tags) => (calls.hasA++, tags.has('a'))],
    }),
  }).build()
  logic.mount()
  logic.values.hasA
  track('Set', logic, calls, 'hasA', ['tags.set:a'], [
    ['add b', () => logic.actions.setAdd('b'), false, 0],
    ['add a', () => logic.actions.setAdd('a'), true, 1],
  ])

  // Array indices
  resetContext({ atomicSelectors: true })
  calls = { first: 0, firstTwo: 0 }
  logic = kea({
    path: () => ['guard', 'r3', 'array'],
    actions: { listSet: (index, value) => ({ index, value }) },
    reducers: {
      list: [[10, 20, 30], { listSet: (s, { index, value }) => s.map((v, i) => (i === index ? value : v)) }],
    },
    selectors: ({ selectors }) => ({
      first: [() => [selectors.list], (list) => (calls.first++, list[0])],
      firstTwo: [() => [selectors.list], (list) => (calls.firstTwo++, list[0] + list[1])],
    }),
  }).build()
  logic.mount()
  logic.values.first
  logic.values.firstTwo
  track('Array', logic, calls, 'first', ['list.0'], [
    ['set index 2', () => logic.actions.listSet(2, 99), 10, 0],
    ['set index 1', () => logic.actions.listSet(1, 21), 10, 0],
    ['set index 0', () => logic.actions.listSet(0, 11), 11, 1],
  ])
  track('Array', logic, calls, 'firstTwo', ['list.0', 'list.1'], [
    ['set index 2', () => logic.actions.listSet(2, 98), 32, 0],
    ['set index 1', () => logic.actions.listSet(1, 22), 33, 1],
  ])
})
