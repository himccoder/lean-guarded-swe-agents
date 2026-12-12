const h = require('./h.js')
h.run(async () => {
  h.need()
  const mkClass = (deps) => eval('(class Svc { constructor(' + deps.join(',') + ') { this.x = 1 } })')
  const shapes = {
    'asFunction, rejects': (e, deps) => h.mk('f', deps).initializer(async () => { throw e }),
    'asFunction, sync throw': (e, deps) => h.mk('f', deps).initializer(() => { throw e }),
    'asClass, rejects': (e, deps) => h.asClass(mkClass(deps)).singleton().initializer(() => Promise.reject(e)),
    'asClass, sync throw': (e, deps) => h.asClass(mkClass(deps)).singleton().initializer(() => { throw e }),
  }
  for (const where of ['single', 'second-level']) {
    for (const [label, mkr] of Object.entries(shapes)) {
      const orig = new Error('connect ECONNREFUSED 10.0.0.9')
      const c = h.createContainer(h.CLASSIC)
      let failing
      if (where === 'single') { failing = 'databasePool'; c.register({ databasePool: mkr(orig, []) }) }
      else {
        failing = 'reportingDb'
        c.register({ databasePool: h.mk('databasePool', []).initializer(async (i) => i), reportingDb: mkr(orig, ['databasePool']) })
      }
      const { err } = await h.tryInit(c, { concurrency: 5 })
      const tag = `${label}, failing "${failing}" (${where})`
      if (!err) h.fail(`${tag}: initialize() should fail`)
      if (err.name !== 'AwilixInitializationError') h.fail(`${tag}: expected AwilixInitializationError, got ${err.name}: ${String(err.message).slice(0, 100)}`)
      if (!String(err.message).includes(failing)) h.fail(`${tag}: message should contain the registration name "${failing}"; got: ${String(err.message).slice(0, 150)}`)
      if (!String(err.message).includes('connect ECONNREFUSED 10.0.0.9')) h.fail(`${tag}: message should contain the original error message; got: ${String(err.message).slice(0, 150)}`)
      if (err.cause !== orig) h.fail(`${tag}: err.cause should be the original error object; got ${err.cause && err.cause.message}`)
    }
  }
})
