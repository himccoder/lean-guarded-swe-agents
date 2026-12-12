const h = require('./h.js')
h.run(async () => {
  h.need()
  for (const limit of [1, 2, 3]) {
    let inflight = 0, max = 0, done = 0
    const c = h.createContainer()
    const regs = {}
    for (let i = 0; i < 7; i++) {
      regs['s' + i] = h.asFunction(() => ({ i })).singleton().initializer(async (inst) => {
        inflight++; max = Math.max(max, inflight)
        await h.sleep(40)
        inflight--; done++
        return inst
      })
    }
    c.register(regs)
    const { err } = await h.tryInit(c, { concurrency: limit })
    if (err) h.fail(`initialize({concurrency: ${limit}}) failed: ${err && err.message}`)
    if (done !== 7) h.fail(`initialize({concurrency: ${limit}}) should run all 7 initializers; ${done} completed`)
    if (max > limit) h.fail(`initialize({concurrency: ${limit}}) with 7 independent services: expected at most ${limit} initializers running at once, observed ${max}`)
  }
})
