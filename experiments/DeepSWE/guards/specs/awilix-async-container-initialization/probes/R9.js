const h = require('./h.js')
h.run(async () => {
  const { lib } = h
  // existing behavior: registrations without initializers resolve with no initialize() call (all lifetimes, all resolvers)
  class K { constructor() { this.k = 1 } }
  const c = h.createContainer()
  c.register({
    v: lib.asValue(42),
    f: h.asFunction(() => ({ f: 1 })).singleton(),
    k: h.asClass(K).scoped(),
    t: h.asFunction(() => ({ t: 1 })),
  })
  if (c.resolve('v') !== 42 || c.resolve('f').f !== 1 || !(c.resolve('k') instanceof K) || c.resolve('t').t !== 1)
    h.fail('registrations without initializers should resolve normally without calling initialize()')
  if (c.cradle.f !== c.resolve('f')) h.fail('cradle access to a plain singleton changed')
  // when the container also holds initializer-bearing registrations, plain ones still resolve before initialize()
  const m = h.hasApi()
  if (m) return
  const c2 = h.createContainer()
  c2.register({
    plain: h.asFunction(() => ({ p: 1 })).singleton(),
    plainVal: lib.asValue('x'),
    withInit: h.asFunction(() => ({ w: 1 })).singleton().initializer(async (i) => i),
  })
  try {
    if (c2.resolve('plain').p !== 1 || c2.resolve('plainVal') !== 'x') h.fail('plain registrations resolved wrongly before initialize()')
  } catch (e) { h.fail('resolving a service WITHOUT an initializer before initialize() threw: ' + (e && e.message)) }
  await h.tryInit(c2)
  try { c2.resolve('plain') } catch (e) { h.fail('resolving a plain service after initialize() threw: ' + (e && e.message)) }
})
