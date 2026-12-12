// exclusion modifiers after a two-sided frame, for every frame mode
const { mk, check, finish } = require('./h.js')
const db = mk()
const excl = [['excludeCurrentRow', 'exclude current row'], ['excludeGroup', 'exclude group'], ['excludeTies', 'exclude ties'], ['excludeNoOthers', 'exclude no others']]
for (const mode of ['rows', 'range', 'groups']) for (const [m, txt] of excl) {
  check(`${mode}(b => b.betweenPreceding(1).andFollowing(1).${m}())`, () => db.selectFrom('person').select((eb) => eb.fn.sum('x').over((ob) => ob.partitionBy('p').orderBy('x')[mode]((b) => b.betweenPreceding(1).andFollowing(1)[m]())).as('w')),
    `sum("x") over(partition by "p" order by "x" ${mode} between 1 preceding and 1 following ${txt})`)
}
check('exclusion after default-looking frame, no plugin', () => db.selectFrom('person').select((eb) => eb.fn.sum('x').over((ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andCurrentRow().excludeTies())).as('w')),
  'over(order by "x" range between unbounded preceding and current row exclude ties)')
finish()
