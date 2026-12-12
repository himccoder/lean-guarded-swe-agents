import { kea, resetContext } from '../../src'
const { probe, fail, eq, sorted, sel } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const calls = { name: 0, nameAge: 0, city: 0 }
  const logic = kea({
    path: () => ['guard', 'r2'],
    actions: {
      setName: (name) => ({ name }),
      setAge: (age) => ({ age }),
      setCity: (city) => ({ city }),
      setZip: (zip) => ({ zip }),
    },
    reducers: {
      user: [
        { name: 'ann', age: 3, profile: { city: 'oslo', zip: '1' } },
        {
          setName: (s, { name }) => ({ ...s, name }),
          setAge: (s, { age }) => ({ ...s, age }),
          setCity: (s, { city }) => ({ ...s, profile: { ...s.profile, city } }),
          setZip: (s, { zip }) => ({ ...s, profile: { ...s.profile, zip } }),
        },
      ],
    },
    selectors: ({ selectors }) => ({
      userName: [() => [selectors.user], (user) => (calls.name++, user.name)],
      nameAge: [() => [selectors.user], (user) => (calls.nameAge++, user.name + ':' + user.age)],
      city: [() => [selectors.user], (user) => (calls.city++, user.profile.city)],
    }),
  }).build()
  logic.mount()
  const read = () => [logic.values.userName, logic.values.nameAge, logic.values.city]
  eq(read(), ['ann', 'ann:3', 'oslo'], 'initial values')

  const step = (label, run, expectedValues, expectedDelta) => {
    const before = { ...calls }
    run()
    eq(read(), expectedValues, `values after ${label}`)
    const delta = {}
    for (const k of Object.keys(calls)) delta[k] = calls[k] - before[k]
    eq(delta, expectedDelta, `re-evaluations (userName=name, nameAge, city) after ${label}`)
  }
  step('setAge(4)', () => logic.actions.setAge(4), ['ann', 'ann:4', 'oslo'], { name: 0, nameAge: 1, city: 0 })
  step('setName("bob")', () => logic.actions.setName('bob'), ['bob', 'bob:4', 'oslo'], { name: 1, nameAge: 1, city: 0 })
  step('setName("bob") again (same leaf value)', () => logic.actions.setName('bob'), ['bob', 'bob:4', 'oslo'], { name: 0, nameAge: 0, city: 0 })
  step('setZip("2") (sibling leaf profile.zip)', () => logic.actions.setZip('2'), ['bob', 'bob:4', 'oslo'], { name: 0, nameAge: 0, city: 0 })
  step('setCity("rome")', () => logic.actions.setCity('rome'), ['bob', 'bob:4', 'rome'], { name: 0, nameAge: 0, city: 1 })
  eq(sorted(sel(logic, 'userName').dependencies), ['user.name'], 'dependencies of userName (reads user.name only)')
  eq(sorted(sel(logic, 'nameAge').dependencies), ['user.age', 'user.name'], 'dependencies of nameAge (reads user.name and user.age)')
  eq(sorted(sel(logic, 'city').dependencies), ['user.profile.city'], 'dependencies of city (reads user.profile.city)')
})
