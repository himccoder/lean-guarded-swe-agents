// Shared helpers for probes. Compiles queries with a dummy Postgres dialect (no DB needed).
const k = require(process.env.KYSELY_BUNDLE)
const { Kysely, PostgresAdapter, PostgresIntrospector, PostgresQueryCompiler, DummyDriver, sql } = k
function mk(plugins = []) {
  return new Kysely({
    dialect: {
      createAdapter: () => new PostgresAdapter(),
      createDriver: () => new DummyDriver(),
      createIntrospector: (db) => new PostgresIntrospector(db),
      createQueryCompiler: () => new PostgresQueryCompiler(),
    },
    plugins,
  })
}
// lower-case, collapse whitespace, drop spaces around ( ) ,
const norm = (s) => s.toLowerCase().replace(/\s+/g, ' ').replace(/\s*([(),])\s*/g, '$1').trim()
// compile and replace $n by the literal parameter value so parameterized vs inline is not distinguished
function sqlOf(q, { inline = true } = {}) {
  const c = q.compile()
  let s = c.sql
  if (inline) s = s.replace(/\$(\d+)/g, (_, n) => String(c.parameters[Number(n) - 1]))
  return { sql: norm(s), raw: c.sql, params: c.parameters }
}
const failures = []
function check(label, fn, expected, opts) {
  try {
    const r = sqlOf(fn(), opts)
    const exp = typeof expected === 'string' ? [expected] : expected
    if (!exp.some((e) => r.sql.includes(norm(e)))) {
      failures.push(`${label}: expected SQL containing ${JSON.stringify(norm(exp[0]))}; got ${JSON.stringify(r.sql)}`)
    }
  } catch (e) {
    failures.push(`${label}: threw ${String(e && e.message || e).split('\n')[0]}`)
  }
}
function finish() {
  if (failures.length) {
    console.log(failures.slice(0, 5).join('\n') + (failures.length > 5 ? `\n(+${failures.length - 5} more failures)` : ''))
    process.exit(1)
  }
  process.exit(0)
}
module.exports = { k, mk, sql, norm, sqlOf, check, finish, failures }
