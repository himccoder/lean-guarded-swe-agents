import { kea, resetContext, reducers, selectors } from '../../src'
const { probe, fail, eq } = require('./zz_guard_lib')
const make = () =>
  kea({
    path: () => ['guard', 'r1'],
    actions: { setName: (name) => ({ name }) },
    reducers: { user: [{ name: 'ann', age: 3 }, { setName: (s, { name }) => ({ ...s, name }) }] },
    selectors: ({ selectors }) => ({ userName: [() => [selectors.user], (user) => user.name] }),
  })
function check(label, opts) {
  if (opts === undefined) resetContext()
  else resetContext(opts)
  const wrapper = make()
  const logic = wrapper.build()
  logic.mount()
  if (logic.selectorHealth !== undefined) fail(`${label}: logic.selectorHealth must be undefined, observed typeof ${typeof logic.selectorHealth}`)
  if (wrapper.selectorHealth !== undefined) fail(`${label}: logic.selectorHealth (via wrapper) must be undefined, observed typeof ${typeof wrapper.selectorHealth}`)
  eq(logic.values.userName, 'ann', `${label}: value of userName`)
  logic.actions.setName('bob')
  eq(logic.values.userName, 'bob', `${label}: value of userName after setName`)
}
probe(async () => {
  check('resetContext()', undefined)
  check('resetContext({})', {})
  check('resetContext({ atomicSelectors: false })', { atomicSelectors: false })
  // a previous context with the option enabled must not leak into the next default one
  resetContext({ atomicSelectors: true })
  make().build().mount()
  check('resetContext() after an atomic context', undefined)
})
