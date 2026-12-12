import { kea, resetContext, connect, afterMount, beforeUnmount, listeners } from '../../src'
const { probe, fail, eq } = require('./zz_guard_lib')

function scenario(atomic) {
  const log = []
  const names = [
    'beforeBuild', 'afterBuild', 'beforeMount', 'afterMount', 'beforeAttach', 'afterAttach',
    'beforeUnmount', 'afterUnmount', 'beforeDetach', 'afterDetach',
  ]
  const events = {}
  for (const n of names) events[n] = (logic) => log.push(`plugin:${n}:${logic.pathString}`)
  const opts = { plugins: [{ name: 'guard-recorder', events }] }
  if (atomic) opts.atomicSelectors = true
  resetContext(opts)

  const a = kea({
    path: () => ['guard', 'r9', 'a'],
    actions: { bump: true },
    reducers: { count: [0, { bump: (s) => s + 1 }], user: [{ name: 'ann', age: 1 }, {}] },
    selectors: ({ selectors }) => ({
      double: [() => [selectors.count], (c) => c * 2],
      userName: [() => [selectors.user], (u) => u.name],
    }),
    listeners: ({ values }) => ({ bump: () => log.push(`listener:a:bump:${values.count}`) }),
    events: ({ values }) => ({
      afterMount: () => log.push(`hook:a:afterMount:count=${values.count}:double=${values.double}`),
      beforeUnmount: () => log.push(`hook:a:beforeUnmount:count=${values.count}`),
    }),
  })
  const b = kea({
    path: () => ['guard', 'r9', 'b'],
    connect: () => ({ values: [a, ['double', 'userName']], actions: [a, ['bump']] }),
    selectors: ({ selectors }) => ({ label: [() => [selectors.double, selectors.userName], (d, n) => `${n}-${d}`] }),
    events: ({ actions, values }) => ({
      afterMount: () => {
        log.push(`hook:b:afterMount:label=${values.label}`)
        actions.bump()
        log.push(`hook:b:afterMount:after-bump:label=${values.label}`)
      },
      beforeUnmount: () => log.push(`hook:b:beforeUnmount:label=${values.label}`),
    }),
  })
  const c = kea({
    path: () => ['guard', 'r9', 'c'],
    connect: { logic: [b] },
    events: { afterMount: () => log.push('hook:c:afterMount') },
  })
  const unmountC = c.mount()
  log.push('--mounted c')
  const unmountA = a.mount()
  log.push('--mounted a again')
  unmountC()
  log.push('--unmounted c')
  unmountA()
  log.push('--unmounted a')
  return log
}

probe(async () => {
  const base = scenario(false)
  const atomic = scenario(true)
  if (base.length < 10) fail('scenario sanity check failed: too few lifecycle events recorded without atomicSelectors: ' + base.length)
  if (JSON.stringify(base) !== JSON.stringify(atomic)) {
    let i = 0
    while (i < base.length && base[i] === atomic[i]) i++
    fail(
      `lifecycle events/hooks differ with atomicSelectors: true. First difference at index ${i}: ` +
        `without atomicSelectors "${base[i]}", with atomicSelectors "${atomic[i]}"`,
    )
  }
})
