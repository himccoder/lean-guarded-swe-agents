import { kea, resetContext, actions, reducers, selectors } from '../../src'
const { probe, fail, eq, health } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const logic = kea({
    path: () => ['guard', 'r0'],
    actions: { setName: (name) => ({ name }) },
    reducers: {
      user: [{ name: 'ann', age: 3 }, { setName: (s, { name }) => ({ ...s, name }) }],
    },
    selectors: ({ selectors }) => ({
      userName: [() => [selectors.user], (user) => user.name],
    }),
  }).build()
  logic.mount()
  if (typeof logic.selectorHealth !== 'function') {
    fail('resetContext({ atomicSelectors: true }) was used but logic.selectorHealth is not a function (typeof ' + typeof logic.selectorHealth + ')')
  }
  eq(logic.values.userName, 'ann', 'value of selector userName')
  const h = logic.selectorHealth()
  if (!h || typeof h !== 'object' || !h.selectors || !h.selectors.userName || !Array.isArray(h.topologicalOrder)) {
    fail('selectorHealth() must return { selectors: { userName: {...} }, topologicalOrder: [...] }; observed ' + JSON.stringify(h))
  }
  const e = h.selectors.userName
  eq(e.dependencies, ['user.name'], 'selectorHealth().selectors.userName.dependencies')
  logic.actions.setName('bob')
  eq(logic.values.userName, 'bob', 'value of userName after setName')
})
