const h = require('./h.js')
h.run(async () => {
  h.need()
  const ini = async (i) => i
  const mkCycle = () => {
    const c = h.createContainer(h.CLASSIC)
    c.register({
      a: h.mk('a', ['b']).initializer(ini),
      b: h.mk('b', ['a']).initializer(ini),
    })
    return c
  }
  const c = mkCycle()
  const first = await h.tryInit(c, { concurrency: 5 })
  if (!first.err) h.fail('initialize() with a cycle a -> b -> a among initializable services should throw AwilixResolutionError; it succeeded')
  if (!(first.err instanceof h.lib.AwilixResolutionError)) h.fail(`circular dependency: expected AwilixResolutionError, got ${first.err.name}: ${String(first.err.message).slice(0, 120)}`)
  // graph-build failure must not put the container in the failed state: retry is allowed
  const again = await h.tryInit(c, { concurrency: 5 })
  if (again.err && /previously failed|Cannot re-initialize/.test(String(again.err.message))) h.fail('after a circular-dependency error, initialize() must not enter the failed state, but a retry threw: ' + String(again.err.message).slice(0, 120))
  c.register({ a: h.mk('a', []).initializer(ini) })
  const fixed = await h.tryInit(c, { concurrency: 5 })
  if (fixed.err) h.fail('after breaking the cycle (re-registering "a" without dependencies), initialize() should succeed; got ' + fixed.err.name + ': ' + String(fixed.err.message).slice(0, 150))
  try { c.resolve('a'); c.resolve('b') } catch (e) { h.fail('after the retried initialize(), resolving a / b threw: ' + (e && e.message)) }
})
