import { resetContext } from '../../src'
const { probe, fail, eq, sorted, health, chainLogic } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const { logic, calls } = chainLogic()
  logic.values.shout
  logic.values.nameAge
  logic.actions.setName('Bob')
  logic.values.shout
  logic.values.nameAge
  const h = health(logic)
  if (!h || typeof h !== 'object' || !h.selectors || typeof h.selectors !== 'object' || !Array.isArray(h.topologicalOrder)) {
    fail('selectorHealth() must return { selectors: {...}, topologicalOrder: [...] }; observed ' + JSON.stringify(h))
  }
  for (const name of ['userName', 'greeting', 'shout', 'nameAge']) {
    const e = h.selectors[name]
    if (!e) fail(`selectorHealth().selectors has no entry "${name}"; keys: ${JSON.stringify(Object.keys(h.selectors))}`)
    if (!Array.isArray(e.dependencies)) fail(`${name}.dependencies must be an array, observed ${JSON.stringify(e.dependencies)}`)
    if (!Array.isArray(e.dependents)) fail(`${name}.dependents must be an array, observed ${JSON.stringify(e.dependents)}`)
    if (typeof e.evaluations !== 'number') fail(`${name}.evaluations must be a number, observed ${JSON.stringify(e.evaluations)}`)
    if (!(e.dirtyCause === null || typeof e.dirtyCause === 'string')) fail(`${name}.dirtyCause must be a string or null, observed ${JSON.stringify(e.dirtyCause)}`)
    eq(e.evaluations, calls[name], `${name}.evaluations (number of compute-function invocations)`)
  }
  eq(sorted(h.selectors.userName.dependencies), ['user.name'], 'userName.dependencies')
  eq(sorted(h.selectors.greeting.dependencies), ['userName'], 'greeting.dependencies (local selector name)')
  eq(sorted(h.selectors.shout.dependencies), ['greeting'], 'shout.dependencies (local selector name)')
  eq(sorted(h.selectors.nameAge.dependencies), ['user.age', 'user.name'], 'nameAge.dependencies')
  eq(sorted(h.selectors.userName.dependents), ['greeting'], 'userName.dependents')
  eq(sorted(h.selectors.greeting.dependents), ['shout'], 'greeting.dependents')
  eq(h.selectors.shout.dependents, [], 'shout.dependents')
  eq(h.selectors.nameAge.dependents, [], 'nameAge.dependents')
  const order = h.topologicalOrder
  for (const n of ['userName', 'greeting', 'shout', 'nameAge']) {
    if (!order.includes(n)) fail(`topologicalOrder must list selector "${n}"; observed ${JSON.stringify(order)}`)
  }
  if (!(order.indexOf('userName') < order.indexOf('greeting') && order.indexOf('greeting') < order.indexOf('shout'))) {
    fail(`topologicalOrder must list dependencies before dependents (userName < greeting < shout); observed ${JSON.stringify(order)}`)
  }
})
