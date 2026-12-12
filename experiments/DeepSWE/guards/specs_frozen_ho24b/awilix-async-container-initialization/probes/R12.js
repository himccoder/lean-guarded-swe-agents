const h = require('./h.js')
h.run(async () => {
  h.need()
  const c = h.createContainer()
  let calls = 0
  c.register({ db: h.asFunction(() => ({})).singleton().initializer(async () => { calls++; throw new Error('fail-once') }) })
  const first = await h.tryInit(c, { concurrency: 5 })
  if (!first.err) h.fail('first initialize() should fail (initializer rejects)')
  const second = await h.tryInit(c, { concurrency: 5 })
  if (!second.err) h.fail('initialize() again after a failed initialization should throw; it succeeded')
  if (!/previously failed|Cannot re-initialize/.test(String(second.err.message)))
    h.fail('re-initialization after failure: message should match /previously failed|Cannot re-initialize/; got: ' + String(second.err.message).slice(0, 150))
})
