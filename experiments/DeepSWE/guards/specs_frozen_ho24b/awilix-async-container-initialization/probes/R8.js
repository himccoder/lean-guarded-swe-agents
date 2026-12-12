const h = require('./h.js')
h.run(async () => {
  h.need()
  let sInits = 0, xInits = 0
  const root = h.createContainer()
  root.register({
    s: h.asFunction(() => ({ kind: 's' })).singleton().initializer(async (i) => { sInits++; i.init = true; return i }),
    x: h.asFunction(() => ({ kind: 'x' })).scoped().initializer(async (i) => { xInits++; i.init = true; return i }),
  })
  const r = await h.tryInit(root, { concurrency: 5 })
  if (r.err) h.fail('root.initialize() failed: ' + (r.err && r.err.message))
  const s0 = sInits
  if (s0 !== 1) h.skip('root initialize() ran the singleton initializer ' + s0 + ' times (expected 1)')
  const sc1 = root.createScope(), sc2 = root.createScope()
  const a = await h.tryInit(sc1, { concurrency: 5 })
  if (a.err) h.fail('scope.initialize() failed: ' + (a.err && a.err.message))
  if (sInits !== 1) h.fail(`scope.initialize() must not re-initialize the parent's singleton; singleton initializer calls = ${sInits}, expected 1`)
  let x1
  try { x1 = sc1.resolve('x') } catch (e) { h.fail('after scope.initialize(), resolve("x") in that scope threw: ' + (e && e.message)) }
  if (!x1 || x1.init !== true) h.fail('scoped service "x" in an initialized scope should have been initialized (its initializer should have run for that scope)')
  const b = await h.tryInit(sc2, { concurrency: 5 })
  if (b.err) h.fail('second scope.initialize() failed (scopes should initialize independently): ' + (b.err && b.err.message))
  let x2
  try { x2 = sc2.resolve('x') } catch (e) { h.fail('after sc2.initialize(), resolve("x") in sc2 threw: ' + (e && e.message)) }
  if (!x2 || x2.init !== true || x2 === x1) h.fail('each scope should get its own initialized instance of scoped "x"')
  if (sInits !== 1) h.fail(`parent singleton initializer calls = ${sInits} after two scope initializations, expected 1`)
  if (root.resolve('s').init !== true || sc1.resolve('s') !== root.resolve('s')) h.fail('parent singleton "s" should stay the initialized instance shared with scopes')
})
