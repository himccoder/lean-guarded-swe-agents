// SimplifyFramePlugin strips extents equal to the implicit defaults
const { k, mk, check, finish, failures } = require('./h.js')
if (typeof k.SimplifyFramePlugin !== 'function') {
  console.log('SimplifyFramePlugin is not exported from the library entry point (src/index.ts), or is not a class')
  process.exit(1)
}
let db
try { db = mk([new k.SimplifyFramePlugin()]) } catch (e) { console.log('new SimplifyFramePlugin() threw: ' + e.message); process.exit(1) }
const sel = (f) => () => db.selectFrom('person').select((eb) => f(eb).as('w'))
const defaultOrdered = (b) => b.betweenUnboundedPreceding().andCurrentRow()
const defaultUnordered = (b) => b.betweenUnboundedPreceding().andUnboundedFollowing()
check(`order by + range between unbounded preceding and current row`, sel((eb) => eb.fn.sum('x').over((ob) => ob.orderBy('x').range(defaultOrdered))), `sum("x") over(order by "x")`)
check(`no order by + range between unbounded preceding and unbounded following`, sel((eb) => eb.fn.sum('x').over((ob) => ob.range(defaultUnordered))), `sum("x") over()`)
check(`partition by + order by (desc, 2 items) + default extent`, sel((eb) => eb.fn.sum('x').over((ob) => ob.partitionBy('p').orderBy('x', 'desc').orderBy('y').range(defaultOrdered))), `sum("x") over(partition by "p" order by "x" desc, "y")`)
check(`partition by only + default unordered extent`, sel((eb) => eb.fn.sum('x').over((ob) => ob.partitionBy('p').range(defaultUnordered))), `sum("x") over(partition by "p")`)
check(`extent set before orderBy in the chain`, sel((eb) => eb.fn.sum('x').over((ob) => ob.range(defaultOrdered).orderBy('x'))), `sum("x") over(order by "x")`)
check(`ranking function with redundant extent`, sel((eb) => eb.fn.rowNumber().over((ob) => ob.orderBy('x').range(defaultOrdered))), `row_number() over(order by "x")`)
check(`value accessor with ignore nulls and redundant extent`, sel((eb) => eb.fn.firstValue('a').ignoreNulls().over((ob) => ob.orderBy('x').range(defaultOrdered))), `first_value("a") ignore nulls over(order by "x")`)
check(`redundant extent inside a subquery in FROM`, () => db.selectFrom((qb) => qb.selectFrom('person').select((eb) => eb.fn.sum('x').over((ob) => ob.orderBy('x').range(defaultOrdered)).as('w')).as('t')).selectAll(),
  `from (select sum("x") over(order by "x") as "w" from "person") as "t"`)
check(`redundant extent inside a CTE`, () => db.with('c', (qb) => qb.selectFrom('person').select((eb) => eb.fn.sum('x').over((ob) => ob.range(defaultUnordered)).as('w'))).selectFrom('c').selectAll(),
  `with "c" as (select sum("x") over() as "w" from "person")`)
check(`two windows in one select, both redundant`, () => db.selectFrom('person').select((eb) => [
    eb.fn.sum('x').over((ob) => ob.orderBy('x').range(defaultOrdered)).as('a'),
    eb.fn.sum('x').over((ob) => ob.range(defaultUnordered)).as('b')]),
  `select sum("x") over(order by "x") as "a", sum("x") over() as "b"`)
finish()
