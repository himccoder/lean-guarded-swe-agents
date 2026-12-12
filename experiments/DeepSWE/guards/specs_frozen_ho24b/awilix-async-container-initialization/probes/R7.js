const h = require('./h.js')
h.run(async () => {
  h.need()
  let calls = 0
  const c = h.createContainer()
  c.register({ slow: h.asFunction(() => ({ v: 1 })).singleton().initializer(async (i) => { calls++; await h.sleep(500); return i }) })
  const first = await h.tryInit(c, { concurrency: 5 })
  if (first.err) h.fail('first initialize() failed: ' + (first.err && first.err.message))
  const t0 = Date.now()
  const second = await h.tryInit(c, { concurrency: 5 })
  const dt = Date.now() - t0
  if (second.err) h.fail('second initialize() after a successful one should not throw; got: ' + (second.err && second.err.message))
  if (calls !== 1) h.fail(`second initialize() re-ran initializers: initializer calls = ${calls}, expected 1`)
  if (dt > 250) h.fail(`second initialize() after success should return immediately; it took ${dt}ms (initializer takes 500ms)`)
  const third = await h.tryInit(c)
  if (third.err || calls !== 1) h.fail('third initialize() (no options) after success should be a no-op; calls=' + calls + ' err=' + (third.err && third.err.message))
})
