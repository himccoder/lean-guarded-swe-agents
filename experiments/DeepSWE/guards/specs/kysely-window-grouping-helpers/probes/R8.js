// two-sided frames: every betweenX() starter completed by every andY()
const { mk, check, finish } = require('./h.js')
const db = mk()
const starts = [['betweenUnboundedPreceding', [], 'unbounded preceding'], ['betweenPreceding', [1], '1 preceding'], ['betweenCurrentRow', [], 'current row'], ['betweenFollowing', [2], '2 following']]
const ends = [['andUnboundedPreceding', [], 'unbounded preceding'], ['andPreceding', [3], '3 preceding'], ['andCurrentRow', [], 'current row'], ['andFollowing', [4], '4 following'], ['andUnboundedFollowing', [], 'unbounded following']]
for (const mode of ['rows', 'range', 'groups']) for (const [s, sa, st] of starts) for (const [e, ea, et] of ends) {
  check(`${mode}(b => b.${s}(${sa}).${e}(${ea}))`, () => db.selectFrom('person').select((eb) => eb.fn.sum('x').over((ob) => ob.orderBy('x')[mode]((b) => b[s](...sa)[e](...ea))).as('w')),
    `sum("x") over(order by "x" ${mode} between ${st} and ${et})`)
}
finish()
