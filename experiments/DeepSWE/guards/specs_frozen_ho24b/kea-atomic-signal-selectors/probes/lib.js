const fs = require('fs')
function write(code, msg) {
  fs.writeFileSync(process.env.GUARD_TMP + '/result.json', JSON.stringify({ code, msg }))
}
function fail(msg) {
  const e = new Error(msg)
  e.guardViolation = true
  throw e
}
function noinfo(msg) {
  const e = new Error(msg)
  e.guardNoInfo = true
  throw e
}
function probe(fn) {
  test('guard probe', async () => {
    try {
      await fn()
      write(0, 'ok')
    } catch (e) {
      if (e && e.guardViolation) write(1, e.message)
      else if (e && e.guardNoInfo) write(2, e.message)
      else write(2, 'could not evaluate (unrelated error): ' + String((e && (e.stack || e.message)) || e).slice(0, 500))
    }
  })
}
const j = (x) => JSON.stringify(x)
function eq(actual, expected, what) {
  if (j(actual) !== j(expected)) fail(`${what}: expected ${j(expected)}, observed ${j(actual)}`)
}
function sorted(a) {
  return [...a].sort()
}
function health(logic) {
  if (typeof logic.selectorHealth !== 'function') noinfo('logic.selectorHealth() is not available (expected a function)')
  return logic.selectorHealth()
}
function sel(logic, name) {
  const h = health(logic)
  if (!h || !h.selectors || !h.selectors[name]) noinfo(`selectorHealth().selectors has no entry "${name}"`)
  return h.selectors[name]
}
module.exports = { probe, fail, noinfo, eq, sorted, health, sel, j }
// shared fixture: user reducer + userName -> greeting -> shout chain (selectors listed in reverse order on purpose)
function chainLogic(extra = {}) {
  const { kea } = require('../../src')
  const calls = { userName: 0, greeting: 0, shout: 0, nameAge: 0 }
  const logic = kea({
    path: () => ['guard', 'chain'],
    actions: { setName: (name) => ({ name }), setAge: (age) => ({ age }) },
    reducers: {
      user: [
        { name: 'ann', age: 3 },
        { setName: (s, { name }) => ({ ...s, name }), setAge: (s, { age }) => ({ ...s, age }) },
      ],
    },
    selectors: ({ selectors }) => ({
      shout: [() => [selectors.greeting], (greeting) => (calls.shout++, greeting.toUpperCase())],
      greeting: [() => [selectors.userName], (userName) => (calls.greeting++, 'hi ' + userName)],
      userName: [() => [selectors.user], (user) => (calls.userName++, user.name.toLowerCase())],
      nameAge: [() => [selectors.user], (user) => (calls.nameAge++, user.name + ':' + user.age)],
    }),
    ...extra,
  }).build()
  logic.mount()
  return { logic, calls }
}
module.exports.chainLogic = chainLogic
