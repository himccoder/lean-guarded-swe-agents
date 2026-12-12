// groupByCube / groupByRollup: flat comma-separated column lists
const { mk, check, finish } = require('./h.js')
const db = mk()
const q = () => db.selectFrom('person')
for (const [m, kw] of [['groupByCube', 'cube'], ['groupByRollup', 'rollup']]) {
  check(`${m}('a','b')`, () => q().select('a').select('b')[m]('a', 'b'), `group by ${kw}("a", "b")`)
  check(`${m}('a')`, () => q().select('a')[m]('a'), `group by ${kw}("a")`)
  check(`${m}('person.a','person.b','c')`, () => q().select('a')[m]('person.a', 'person.b', 'c'), `group by ${kw}("person"."a", "person"."b", "c")`)
}
finish()
