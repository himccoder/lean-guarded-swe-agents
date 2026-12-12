// respectNulls()/ignoreNulls(): text goes right after the closing paren, before filter/over
const { mk, check, finish } = require('./h.js')
const db = mk()
const accessors = [['firstValue', ['a'], 'first_value("a")'], ['lastValue', ['a'], 'last_value("a")'], ['nthValue', ['a', 2], 'nth_value("a", 2)'], ['lag', ['a', 1], 'lag("a", 1)'], ['lead', ['a'], 'lead("a")']]
for (const [m, args, call] of accessors) for (const [nm, txt] of [['respectNulls', 'respect nulls'], ['ignoreNulls', 'ignore nulls']]) {
  const sel = (f) => () => db.selectFrom('person').select((eb) => f(eb.fn[m](...args)[nm]()).as('w'))
  check(`${m}().${nm}().over(orderBy)`, sel((f) => f.over((ob) => ob.orderBy('id'))), `${call} ${txt} over(order by "id") as "w"`)
  check(`${m}().${nm}() with no over, aliased`, sel((f) => f), `${call} ${txt} as "w"`)
}
const f2 = (nm, txt) => {
  check(`lead().${nm}().filterWhere().over()`, () => db.selectFrom('person').select((eb) => eb.fn.lead('a').filterWhere('b', '>', 1)[nm]().over().as('w')), `lead("a") ${txt} filter(where "b" > 1) over() as "w"`)
  check(`lead().${nm}() chained before filterWhere`, () => db.selectFrom('person').select((eb) => eb.fn.lead('a')[nm]().filterWhere('b', '>', 1).over().as('w')), `lead("a") ${txt} filter(where "b" > 1) over() as "w"`)
  check(`firstValue().${nm}() with frame`, () => db.selectFrom('person').select((eb) => eb.fn.firstValue('a')[nm]().over((ob) => ob.orderBy('id').rows((b) => b.betweenUnboundedPreceding().andCurrentRow())).as('w')),
    `first_value("a") ${txt} over(order by "id" rows between unbounded preceding and current row) as "w"`)
}
f2('respectNulls', 'respect nulls'); f2('ignoreNulls', 'ignore nulls')
finish()
