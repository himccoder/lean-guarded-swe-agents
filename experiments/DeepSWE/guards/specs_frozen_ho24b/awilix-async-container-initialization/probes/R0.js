const h = require('./h.js')
h.run(async () => {
  const m = (() => { try { const r = h.asClass(class A {}).singleton(); return typeof r.initializer === 'function' ? null : 'asClass(...).singleton().initializer is not a function' } catch (e) { return 'threw ' + e } })()
  if (m) h.fail(m)
  if (typeof h.createContainer().initialize !== 'function') h.fail('container.initialize is not a function')
  class DatabasePool { constructor() { this.connected = false } async connect() { this.connected = true } }
  const container = h.createContainer()
  container.register({
    database: h.asClass(DatabasePool).singleton().initializer(async (instance) => { await instance.connect(); return instance }),
  })
  let result
  try { result = await container.initialize({ concurrency: 5 }) } catch (e) { h.fail('container.initialize({concurrency: 5}) threw: ' + (e && e.message)) }
  if (!result || typeof result.totalDuration !== 'number') h.fail('result.totalDuration is not a number: ' + typeof (result && result.totalDuration))
  const mt = result.metrics && result.metrics.database
  if (!mt || typeof mt.duration !== 'number') h.fail('result.metrics.database.duration is not a number')
  if (typeof mt.level !== 'number') h.fail('result.metrics.database.level is not a number')
  const db = container.resolve('database')
  if (!(db instanceof DatabasePool) || !db.connected) h.fail('after initialize(), resolve("database") should be the connected DatabasePool; got ' + JSON.stringify(db))
})
