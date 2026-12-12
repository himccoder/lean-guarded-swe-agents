// SimplifyFramePlugin preserves every extent that is not the implicit default
const { k, mk, check, finish } = require('./h.js')
if (typeof k.SimplifyFramePlugin !== 'function') {
  console.log('SimplifyFramePlugin is not exported from the library entry point (src/index.ts), or is not a class')
  process.exit(1)
}
const { sql } = k
const db = mk([new k.SimplifyFramePlugin()])
const keep = (label, build, expectedOver) =>
  check(label, () => db.selectFrom('person').select((eb) => eb.fn.sum('x').over(build).as('w')), `sum("x") ${expectedOver}`)
keep('rows between unbounded preceding and current row (ordered)', (ob) => ob.orderBy('x').rows((b) => b.betweenUnboundedPreceding().andCurrentRow()), 'over(order by "x" rows between unbounded preceding and current row)')
keep('groups between unbounded preceding and current row (ordered)', (ob) => ob.orderBy('x').groups((b) => b.betweenUnboundedPreceding().andCurrentRow()), 'over(order by "x" groups between unbounded preceding and current row)')
keep('rows between unbounded preceding and unbounded following (unordered)', (ob) => ob.rows((b) => b.betweenUnboundedPreceding().andUnboundedFollowing()), 'over(rows between unbounded preceding and unbounded following)')
keep('groups between unbounded preceding and unbounded following (unordered)', (ob) => ob.groups((b) => b.betweenUnboundedPreceding().andUnboundedFollowing()), 'over(groups between unbounded preceding and unbounded following)')
keep('range default bounds + exclude current row', (ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andCurrentRow().excludeCurrentRow()), 'over(order by "x" range between unbounded preceding and current row exclude current row)')
keep('range default bounds + exclude ties', (ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andCurrentRow().excludeTies()), 'over(order by "x" range between unbounded preceding and current row exclude ties)')
keep('range default bounds + exclude group', (ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andCurrentRow().excludeGroup()), 'over(order by "x" range between unbounded preceding and current row exclude group)')
keep('range default bounds + exclude no others', (ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andCurrentRow().excludeNoOthers()), 'over(order by "x" range between unbounded preceding and current row exclude no others)')
keep('range unbounded-unbounded WITH order by (not the default)', (ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andUnboundedFollowing()), 'over(order by "x" range between unbounded preceding and unbounded following)')
keep('range unbounded preceding..current row WITHOUT order by (not the default)', (ob) => ob.range((b) => b.betweenUnboundedPreceding().andCurrentRow()), 'over(range between unbounded preceding and current row)')
keep('numeric offset bound', (ob) => ob.orderBy('x').range((b) => b.betweenPreceding(1).andCurrentRow()), 'over(order by "x" range between 1 preceding and current row)')
keep('numeric offset on the end bound', (ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andFollowing(2)), 'over(order by "x" range between unbounded preceding and 2 following)')
keep('expression offset', (ob) => ob.orderBy('x').range((b) => b.betweenPreceding(sql`interval '1 day'`).andCurrentRow()), `over(order by "x" range between interval '1 day' preceding and current row)`)
keep('non-default start bound type', (ob) => ob.orderBy('x').range((b) => b.betweenCurrentRow().andUnboundedFollowing()), 'over(order by "x" range between current row and unbounded following)')
keep('range, current row start with partition', (ob) => ob.partitionBy('p').orderBy('x').range((b) => b.betweenCurrentRow().andCurrentRow()), 'over(partition by "p" order by "x" range between current row and current row)')
// unrelated windows are untouched
keep('no frame at all', (ob) => ob.partitionBy('p').orderBy('x', 'desc'), 'over(partition by "p" order by "x" desc)')
keep('empty over', (ob) => ob, 'over()')
// a default and a non-default window in the same query: only the default one is stripped
check('mixed windows in one select', () => db.selectFrom('person').select((eb) => [
    eb.fn.sum('x').over((ob) => ob.orderBy('x').range((b) => b.betweenUnboundedPreceding().andCurrentRow())).as('a'),
    eb.fn.sum('x').over((ob) => ob.orderBy('x').rows((b) => b.betweenUnboundedPreceding().andCurrentRow())).as('b')]),
  `select sum("x") over(order by "x") as "a", sum("x") over(order by "x" rows between unbounded preceding and current row) as "b"`)
finish()
