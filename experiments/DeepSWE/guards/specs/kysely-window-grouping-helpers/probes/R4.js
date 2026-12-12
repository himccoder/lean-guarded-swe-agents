// eb.fn.grouping(column)
const { mk, check, finish } = require('./h.js')
const db = mk()
check(`eb.fn.grouping('a')`, () => db.selectFrom('person').select((eb) => eb.fn.grouping('a').as('g')).groupByRollup('a'), `select grouping("a") as "g" from "person" group by rollup("a")`)
check(`eb.fn.grouping('person.a')`, () => db.selectFrom('person').select((eb) => eb.fn.grouping('person.a').as('g')), `grouping("person"."a") as "g"`)
check(`grouping in select list with other columns and cube`, () => db.selectFrom('person').select(['a', 'b']).select((eb) => [eb.fn.grouping('a').as('ga'), eb.fn.grouping('b').as('gb'), eb.fn.count('id').as('n')]).groupByCube('a', 'b'),
  `select "a", "b", grouping("a") as "ga", grouping("b") as "gb", count("id") as "n" from "person" group by cube("a", "b")`)
finish()
