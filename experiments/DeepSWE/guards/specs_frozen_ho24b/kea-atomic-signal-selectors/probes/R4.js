import { resetContext } from '../../src'
const { probe, fail, eq, chainLogic } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const { logic, calls } = chainLogic()
  const read = () => [logic.values.userName, logic.values.greeting, logic.values.shout]
  eq(read(), ['ann', 'hi ann', 'HI ANN'], 'initial values of userName, greeting, shout')
  const step = (label, run, expectedValues, expectedDelta) => {
    const before = { ...calls }
    run()
    eq(read(), expectedValues, `values (userName, greeting, shout) after ${label}`)
    const delta = [calls.userName - before.userName, calls.greeting - before.greeting, calls.shout - before.shout]
    eq(delta, expectedDelta, `re-evaluations of (userName, greeting, shout) after ${label}`)
  }
  step('setAge(9) (unrelated leaf user.age)', () => logic.actions.setAge(9), ['ann', 'hi ann', 'HI ANN'], [0, 0, 0])
  step('setName("Bob")', () => logic.actions.setName('Bob'), ['bob', 'hi bob', 'HI BOB'], [1, 1, 1])
  step(
    'setName("BOB") (userName recomputes to the same value "bob", so its dependents see unchanged inputs)',
    () => logic.actions.setName('BOB'),
    ['bob', 'hi bob', 'HI BOB'],
    [1, 0, 0],
  )
  step('setAge(10) again', () => logic.actions.setAge(10), ['bob', 'hi bob', 'HI BOB'], [0, 0, 0])
})
