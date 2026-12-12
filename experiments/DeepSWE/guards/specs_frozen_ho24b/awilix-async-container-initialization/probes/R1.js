const h = require('./h.js')
h.run(async () => {
  h.need()
  class Svc { constructor() { this.tag = 'orig' } }
  const cases = [
    ['asClass', () => h.asClass(Svc).singleton()],
    ['asFunction', () => h.asFunction(() => ({ tag: 'orig' })).singleton()],
  ]
  for (const [label, mkr] of cases) {
    for (const mode of ['replace', 'same']) {
      const seen = []
      const c = h.createContainer()
      const replacement = { tag: 'replacement' }
      c.register({
        svc: mkr().initializer(async (inst) => { seen.push(inst); return mode === 'replace' ? replacement : inst }),
      })
      const { err } = await h.tryInit(c, { concurrency: 5 })
      if (err) h.fail(`${label}: initialize() failed: ${err && err.message}`)
      if (seen.length !== 1) h.fail(`${label}: initializer should be called exactly once, was called ${seen.length} times`)
      if (!seen[0] || seen[0].tag !== 'orig') h.fail(`${label}: initializer should receive the resolved instance (tag "orig"), got ${JSON.stringify(seen[0])}`)
      if (label === 'asClass' && !(seen[0] instanceof Svc)) h.fail('asClass: initializer should receive an instance of the registered class')
      let got
      try { got = c.resolve('svc') } catch (e) { h.fail(`${label}: resolve("svc") after initialize() threw: ${e && e.message}`) }
      if (mode === 'replace' && got !== replacement) h.fail(`${label}: initializer returned a replacement; resolve("svc") should return it, got ${JSON.stringify(got)}`)
      if (mode === 'same' && got !== seen[0]) h.fail(`${label}: initializer returned the instance; resolve("svc") should return that same instance`)
    }
  }
  // a dependent sees the replacement of its dependency
  const c = h.createContainer(h.CLASSIC)
  const rep = { tag: 'rep' }
  c.register({
    base: h.mk('base', []).initializer(async () => rep),
    dep: h.mk('dep', ['base']).initializer(async (i) => i),
  })
  const { err } = await h.tryInit(c)
  if (err) h.fail('initialize() with a dependency chain failed: ' + (err && err.message))
  if (c.resolve('dep').deps.base !== rep) h.fail('a service depending on "base" should receive base\'s replacement object (returned by its initializer)')
})
