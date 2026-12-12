const h = require('./h.js')
h.run(async () => {
  h.need()
  // Graph: z (no deps, slow), r (no deps), m1(r) slow, m2(r) fast, d(m1,m2), tail(d)
  const { ev, log, idx } = h.mkLog()
  const delays = { z: 120, r: 30, m1: 80, m2: 10, d: 20, tail: 5 }
  const deps = { z: [], r: [], m1: ['r'], m2: ['r'], d: ['m1', 'm2'], tail: ['d'] }
  const c = h.createContainer(h.CLASSIC)
  const regs = {}
  for (const n of Object.keys(deps)) {
    regs[n] = h.mk(n, deps[n]).initializer(async (i) => { log('start:' + n); await h.sleep(delays[n]); log('end:' + n); return i })
  }
  c.register(regs)
  const { err, res } = await h.tryInit(c, { concurrency: 5 })
  if (err) h.fail('initialize({concurrency: 5}) failed on an acyclic graph: ' + (err && err.message))
  const lv = {}
  for (const n of Object.keys(deps)) {
    const m = res && res.metrics && res.metrics[n]
    if (!m || typeof m.level !== 'number') h.fail(`result.metrics.${n}.level is not a number`)
    lv[n] = m.level
  }
  for (const n of Object.keys(deps)) for (const d of deps[n]) {
    if (!(lv[d] < lv[n])) h.fail(`"${n}" depends on "${d}", so its level must be higher; got level(${d})=${lv[d]}, level(${n})=${lv[n]}`)
    if (!(idx('end:' + d) < idx('start:' + n))) h.fail(`"${d}" must finish initializing before dependent "${n}" starts; event order: ${ev.join(' ')}`)
  }
  for (const x of Object.keys(deps)) for (const y of Object.keys(deps)) {
    if (lv[x] < lv[y] && !(idx('end:' + x) < idx('start:' + y)))
      h.fail(`all level-${lv[x]} services must complete before level-${lv[y]} begins, but "${y}" (level ${lv[y]}) started before "${x}" (level ${lv[x]}) finished; events: ${ev.join(' ')}`)
  }
  // services of one level run in parallel: 3 independent services with a barrier (concurrency 5)
  let started = 0
  let release
  const gate = new Promise((r) => { release = r })
  const c2 = h.createContainer()
  const regs2 = {}
  for (const n of ['p1', 'p2', 'p3']) {
    regs2[n] = h.asFunction(() => ({ n })).singleton().initializer(async (i) => {
      started++
      if (started === 3) release(true)
      const ok = await Promise.race([gate, h.sleep(2500).then(() => false)])
      if (!ok) throw new Error('NOT_PARALLEL')
      return i
    })
  }
  c2.register(regs2)
  const r2 = await h.tryInit(c2, { concurrency: 5 })
  if (r2.err) {
    const msg = String(r2.err && (r2.err.message + ' ' + (r2.err.cause && r2.err.cause.message)))
    if (msg.includes('NOT_PARALLEL')) h.fail('3 independent initializers (same level, concurrency: 5) were not all in flight at the same time; only ' + started + ' started within 2.5s')
    h.fail('initialize({concurrency: 5}) failed on 3 independent services: ' + (r2.err && r2.err.message))
  }
})
