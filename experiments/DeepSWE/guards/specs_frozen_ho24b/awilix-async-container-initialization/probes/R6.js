const h = require('./h.js')
h.run(async () => {
  h.need()
  for (const mode of ['throw', 'reject']) {
    const orig = new Error('original-failure-b')
    const c = h.createContainer(h.CLASSIC)
    const dthrow = async () => { if (mode === 'throw') throw new Error('disposer-exploded'); throw new Error('disposer-exploded') }
    c.register({
      a: h.mk('a', [], { dispose: () => { throw new Error('disposer-exploded') } }).initializer(async (i) => i).disposer(mode === 'throw' ? () => { throw new Error('disposer-exploded') } : dthrow),
      b: h.mk('b', ['a']).initializer(async () => { throw orig }),
    })
    const { err } = await h.tryInit(c, { concurrency: 5 })
    const tag = `disposer of "a" ${mode === 'throw' ? 'throws' : 'rejects'}`
    if (!err) h.fail(`${tag}: initialize() should fail because "b" fails, but succeeded`)
    const msg = String(err && err.message)
    if (msg.includes('disposer-exploded')) h.fail(`${tag}: the error from the disposer replaced the original initialization error; got message: ${msg.slice(0, 120)}`)
    if (!err || err.name !== 'AwilixInitializationError' || err.cause !== orig)
      h.fail(`${tag}: expected AwilixInitializationError with cause === original error of "b"; got name=${err && err.name} message=${msg.slice(0, 100)} cause=${err && err.cause && err.cause.message}`)
  }
})
