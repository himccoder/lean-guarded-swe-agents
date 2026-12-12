// numeric offsets are parameters; Expression offsets are inline SQL
const { k, mk, check, finish, failures, sqlOf } = require('./h.js')
const { sql } = k
const db = mk()
const win = (build) => db.selectFrom('person').select((eb) => eb.fn.sum('x').over(build).as('w'))
function params(label, build, expectedRaw, expectedParams) {
  try {
    const r = sqlOf(win(build), { inline: false })
    if (!r.raw.toLowerCase().replace(/\s+/g, ' ').includes(expectedRaw) || JSON.stringify(r.params.map(Number)) !== JSON.stringify(expectedParams)) {
      failures.push(`${label}: expected SQL containing ${JSON.stringify(expectedRaw)} with parameters ${JSON.stringify(expectedParams)}; got ${JSON.stringify(r.raw)} with parameters ${JSON.stringify(r.params.map(String))}`)
    }
  } catch (e) { failures.push(`${label}: threw ${String(e.message).split('\n')[0]}`) }
}
params('betweenPreceding(2).andFollowing(3)', (ob) => ob.orderBy('x').rows((b) => b.betweenPreceding(2).andFollowing(3)), 'between $1 preceding and $2 following', [2, 3])
params('preceding(5)', (ob) => ob.orderBy('x').groups((b) => b.preceding(5)), 'groups $1 preceding', [5])
params('following(6)', (ob) => ob.orderBy('x').rows((b) => b.following(6)), 'rows $1 following', [6])
params('betweenFollowing(1).andFollowing(7)', (ob) => ob.orderBy('x').rows((b) => b.betweenFollowing(1).andFollowing(7)), 'between $1 following and $2 following', [1, 7])
params('betweenPreceding(8).andPreceding(9)', (ob) => ob.orderBy('x').rows((b) => b.betweenPreceding(8).andPreceding(9)), 'between $1 preceding and $2 preceding', [8, 9])
// Expression<any> offsets are inlined (no parameter)
const ex = (label, build, expected) => check(label, () => win(build), expected, { inline: false })
const iv = (s) => sql.raw(`interval '${s}'`)
ex('preceding(expr)', (ob) => ob.orderBy('x').range((b) => b.preceding(iv('1 day'))), `range interval '1 day' preceding`)
ex('following(expr)', (ob) => ob.orderBy('x').range((b) => b.following(iv('2 days'))), `range interval '2 days' following`)
ex('betweenPreceding(expr).andFollowing(expr)', (ob) => ob.orderBy('x').range((b) => b.betweenPreceding(iv('1 day')).andFollowing(iv('2 days'))), `range between interval '1 day' preceding and interval '2 days' following`)
ex('betweenFollowing(expr).andPreceding(expr)', (ob) => ob.orderBy('x').groups((b) => b.betweenFollowing(sql.raw('1 + 1')).andFollowing(sql.raw('2 + 2'))), `groups between 1 + 1 following and 2 + 2 following`)
ex('andPreceding(expr)', (ob) => ob.orderBy('x').rows((b) => b.betweenUnboundedPreceding().andPreceding(sql.raw('n'))), `rows between unbounded preceding and n preceding`)
ex('literal via sql.lit', (ob) => ob.orderBy('x').rows((b) => b.preceding(sql.lit(4))), `rows 4 preceding`)
finish()
