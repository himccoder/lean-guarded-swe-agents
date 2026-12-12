const h = require('./h.js')
h.run(async () => {
  h.need()
  class DB { }
  const kinds = {
    'asFunction singleton': () => h.asFunction(() => ({})).singleton(),
    'asClass singleton': () => h.asClass(DB).singleton(),
    'asFunction scoped': () => h.asFunction(() => ({})).scoped(),
  }
  for (const [label, mkr] of Object.entries(kinds)) {
    const c = h.createContainer()
    c.register({ database: mkr().initializer(async (i) => i) })
    for (const via of ['resolve', 'cradle']) {
      let thrown
      try { via === 'resolve' ? c.resolve('database') : c.cradle.database } catch (e) { thrown = e }
      if (!thrown) h.fail(`${label}: ${via}("database") before initialize() should throw AwilixNotInitializedError, but returned normally`)
      if (thrown.name !== 'AwilixNotInitializedError') h.fail(`${label}: ${via} before initialize(): expected AwilixNotInitializedError, got ${thrown.name}: ${String(thrown.message).slice(0, 100)}`)
      if (!String(thrown.message).includes('not initialized')) h.fail(`${label}: error message should contain "not initialized"; got: ${String(thrown.message).slice(0, 150)}`)
    }
    const { err } = await h.tryInit(c)
    if (err) h.fail(`${label}: initialize() failed: ${err && err.message}`)
    try { c.resolve('database') } catch (e) { h.fail(`${label}: resolve("database") after initialize() threw: ${e && e.message}`) }
  }
})
