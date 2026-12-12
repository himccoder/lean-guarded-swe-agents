// groupByGroupingSets: each set wrapped in its own parentheses
const { mk, check, finish } = require('./h.js')
const db = mk()
const q = () => db.selectFrom('person').select('a')
check(`groupByGroupingSets(['a','b'],['c'])`, () => q().groupByGroupingSets(['a', 'b'], ['c']), `group by grouping sets(("a", "b"), ("c"))`)
check(`groupByGroupingSets(['a'],['b'],['a','b'])`, () => q().groupByGroupingSets(['a'], ['b'], ['a', 'b']), `group by grouping sets(("a"), ("b"), ("a", "b"))`)
check(`groupByGroupingSets(['person.a','person.b'])`, () => q().groupByGroupingSets(['person.a', 'person.b']), `group by grouping sets(("person"."a", "person"."b"))`)
finish()
