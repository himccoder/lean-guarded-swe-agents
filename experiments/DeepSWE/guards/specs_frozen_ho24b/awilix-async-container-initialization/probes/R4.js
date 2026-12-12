const h = require('./h.js')
h.run(async () => {
  h.need()
  // chain a <- b <- c <- d; `failAt` fails. Disposal order must be the reverse of initialization.
  const chain = ['a', 'b', 'c', 'd']
  const deps = { a: [], b: ['a'], c: ['b'], d: ['c'] }
  for (const failAt of ['d', 'c', 'b']) {
    for (const conc of [5, 1]) {
      for (const how of ['reject', 'throw']) {
        const { ev, log, idx } = h.mkLog()
        const inited = []
        const c = h.createContainer(h.CLASSIC)
        const regs = {}
        for (const n of chain) {
          const rec = (x) => { if (idx('dispose:' + n) < 0) log('dispose:' + n); return x }
          regs[n] = h.mk(n, deps[n], { dispose() { rec() } })
            .initializer(async (i) => {
              await h.sleep(5)
              if (n === failAt) { if (how === 'throw') throw new Error('boom-' + n); return Promise.reject(new Error('boom-' + n)) }
              inited.push(n); return i
            })
            .disposer(() => rec())
        }
        c.register(regs)
        const { err } = await h.tryInit(c, { concurrency: conc })
        const tag = `fail at "${failAt}" (${how}, concurrency ${conc})`
        if (!err) h.fail(`${tag}: initialize() should fail, but succeeded`)
        const ok = chain.slice(0, chain.indexOf(failAt))
        const disposed = ev.filter((e) => e.startsWith('dispose:')).map((e) => e.slice(8))
        for (const n of ok) if (!disposed.includes(n)) h.fail(`${tag}: initialized service "${n}" was not disposed during rollback; dispose calls: [${disposed}]`)
        for (const n of chain.slice(chain.indexOf(failAt) + 1)) if (disposed.includes(n)) h.fail(`${tag}: service "${n}" was never initialized but was disposed`)
        const exp = ok.slice().reverse()
        const got = disposed.filter((n) => ok.includes(n))
        if (JSON.stringify(got) !== JSON.stringify(exp)) h.fail(`${tag}: expected disposal order [${exp}] (reverse of initialization), observed [${got}]`)
      }
    }
  }
})
