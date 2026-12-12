const h = require('./h.js')
h.run(async () => {
  h.need()
  // a (level below) ; x fails fast, y is slow; both in the same level and in flight together
  const { ev, log, idx } = h.mkLog()
  const c = h.createContainer(h.CLASSIC)
  const rec = (n) => { if (idx('dispose:' + n) < 0) log('dispose:' + n) }
  const mkr = (n, deps, ms, failing) => h.mk(n, deps, { dispose() { rec(n) } })
    .initializer(async (i) => {
      log('start:' + n)
      await h.sleep(ms)
      if (failing) { log('fail:' + n); throw new Error('boom-' + n) }
      log('end:' + n)
      return i
    }).disposer(() => rec(n))
  c.register({
    a: mkr('a', [], 5, false),
    x: mkr('x', ['a'], 10, true),
    y: mkr('y', ['a'], 250, false),
  })
  const { err } = await h.tryInit(c, { concurrency: 5 })
  const settled = log('settled')
  if (!err) h.fail('initialize() should fail when "x" rejects, but it succeeded')
  if (idx('start:y') < 0) h.skip('"y" never started, so it was not in flight when "x" failed')
  if (idx('end:y') < 0) h.fail(`"y" was in flight when "x" failed, and should be allowed to complete; events: ${ev.join(' ')}`)
  if (idx('dispose:a') >= 0 && idx('dispose:a') < idx('end:y')) h.fail(`rollback (dispose of "a") began before in-flight "y" completed; events: ${ev.join(' ')}`)
  if (settled < idx('end:y')) h.fail(`initialize() rejected before in-flight "y" completed; events: ${ev.join(' ')}`)
})
