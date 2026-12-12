import { kea, resetContext } from '../../src'
const { probe, fail, eq } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const calls = { summary: 0, left: 0, right: 0, join: 0 }
  const logic = kea({
    path: () => ['guard', 'r7'],
    actions: { setAll: (name, age, theme) => ({ name, age, theme }), setName: (name) => ({ name }) },
    reducers: {
      user: [
        { name: 'ann', age: 3 },
        { setAll: (s, { name, age }) => ({ ...s, name, age }), setName: (s, { name }) => ({ ...s, name }) },
      ],
      settings: [{ theme: 'dark' }, { setAll: (s, { theme }) => ({ ...s, theme }) }],
    },
    selectors: ({ selectors }) => ({
      summary: [
        () => [selectors.user, selectors.settings],
        (user, settings) => (calls.summary++, `${user.name}/${user.age}/${settings.theme}`),
      ],
      join: [
        () => [selectors.left, selectors.right],
        (left, right) => (calls.join++, left + '|' + right),
      ],
      left: [() => [selectors.user], (user) => (calls.left++, user.name)],
      right: [() => [selectors.user], (user) => (calls.right++, user.age)],
    }),
  }).build()
  logic.mount()
  eq([logic.values.summary, logic.values.join], ['ann/3/dark', 'ann|3'], 'initial values')
  const before = { ...calls }
  logic.actions.setAll('bob', 4, 'light')
  eq([logic.values.summary, logic.values.join], ['bob/4/light', 'bob|4'], 'values after one setAll action changing user.name, user.age and settings.theme')
  eq(logic.values.summary, 'bob/4/light', 'second read of summary')
  const delta = {}
  for (const k of Object.keys(calls)) delta[k] = calls[k] - before[k]
  eq(delta, { summary: 1, left: 1, right: 1, join: 1 }, 'evaluations per selector caused by the single setAll action (each exactly once)')
})
