// OverBuilder rows/range/groups with single-bound shorthands; frame compiles after ORDER BY; no plugin => frame emitted verbatim
const { mk, check, finish } = require('./h.js')
const db = mk()
const sel = (build) => () => db.selectFrom('person').select((eb) => eb.fn.sum('x').over(build).as('w'))
const shorthands = [
  ['unboundedPreceding', [], 'unbounded preceding'],
  ['preceding', [2], '2 preceding'],
  ['currentRow', [], 'current row'],
  ['following', [3], '3 following'],
  ['unboundedFollowing', [], 'unbounded following'],
]
for (const mode of ['rows', 'range', 'groups']) {
  for (const [m, args, txt] of shorthands) {
    check(`${mode}(b => b.${m}(${args.join(',')}))`, sel((ob) => ob.orderBy('x')[mode]((b) => b[m](...args))), `sum("x") over(order by "x" ${mode} ${txt})`)
  }
}
check('frame without order by', sel((ob) => ob.rows((b) => b.currentRow())), 'over(rows current row)')
check('partition + order + frame', sel((ob) => ob.partitionBy('p').orderBy('x').rows((b) => b.unboundedPreceding())), 'over(partition by "p" order by "x" rows unbounded preceding)')
check('frame set before partitionBy/orderBy in the chain', sel((ob) => ob.rows((b) => b.unboundedPreceding()).partitionBy('p').orderBy('x')), 'over(partition by "p" order by "x" rows unbounded preceding)')
check('default-looking extent is emitted verbatim without the plugin', sel((ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andCurrentRow())), 'over(order by "x" range between unbounded preceding and current row)')
check('frame on a fn accessor window', () => db.selectFrom('person').select((eb) => eb.fn.count('id').over((ob) => ob.orderBy('id').rows((b) => b.preceding(1))).as('c')), 'count("id") over(order by "id" rows 1 preceding) as "c"')
finish()
