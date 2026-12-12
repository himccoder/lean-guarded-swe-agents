import { kea, resetContext, connect, key, props, getContext } from '../../src'
const { probe, fail, eq } = require('./zz_guard_lib')

function scenario(atomic) {
  resetContext(atomic ? { atomicSelectors: true } : {})
  const out = {}
  const base = kea({
    path: () => ['guard', 'r11', 'base'],
    actions: { setName: (name) => ({ name }), setAge: (age) => ({ age }), add: (n) => ({ n }) },
    reducers: {
      user: [{ name: 'ann', age: 3 }, { setName: (s, { name }) => ({ ...s, name }), setAge: (s, { age }) => ({ ...s, age }) }],
      total: [0, { add: (s, { n }) => s + n }],
    },
    selectors: ({ selectors }) => ({
      userName: [() => [selectors.user], (user) => user.name],
      view: [() => [selectors.user, selectors.total], (user, total) => ({ ...user, total })],
    }),
  })
  const keyed = kea({
    key: (p) => p.id,
    path: (k) => ['guard', 'r11', 'keyed', k],
    props: {},
    connect: () => ({ values: [base, ['userName', 'total']] }),
    selectors: ({ selectors }) => ({
      scaled: [() => [selectors.total, (_, p) => p.mult], (total, mult) => total * mult],
      tagged: [() => [selectors.userName, (_, p) => p.id], (name, id) => `${name}#${id}`],
    }),
  })
  const bl = base.build()
  bl.mount()
  const k1 = keyed({ id: 1, mult: 2 })
  const k2 = keyed({ id: 2, mult: 10 })
  k1.mount()
  k2.mount()
  const snap = (label) => {
    out[label] = {
      base: { ...bl.values },
      k1: { scaled: k1.values.scaled, tagged: k1.values.tagged, total: k1.values.total },
      k2: { scaled: k2.values.scaled, tagged: k2.values.tagged },
      viaSelector: bl.selectors.userName(getContext().store.getState()),
      viaProps: k2.selectors.scaled(getContext().store.getState(), { id: 2, mult: 3 }),
    }
  }
  snap('initial')
  bl.actions.add(5)
  snap('after add')
  bl.actions.setAge(4)
  snap('after setAge')
  bl.actions.setName('bob')
  snap('after setName')
  // reading without change gives the very same (memoized) object
  const v1 = bl.values.view
  const v2 = bl.values.view
  out.sameRefWithoutChange = v1 === v2
  bl.actions.setAge(5)
  out.refChangesWhenInputsChange = bl.values.view !== v1
  return out
}

probe(async () => {
  const a = scenario(false)
  if (a.sameRefWithoutChange !== true) fail('sanity: without atomicSelectors repeated reads should be identical')
  const b = scenario(true)
  if (JSON.stringify(a) !== JSON.stringify(b)) {
    const keys = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]))
    fail(
      `with atomicSelectors: true, selector/value results differ from the default engine at ${keys.join(', ')}: ` +
        `default ${JSON.stringify(a[keys[0]])} vs atomic ${JSON.stringify(b[keys[0]])}`,
    )
  }
})
