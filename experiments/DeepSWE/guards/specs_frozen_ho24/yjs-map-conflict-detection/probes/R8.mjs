import { Y, fail, pass, concurrent, replica, thrown, isMapConflictError, sv, short } from './lib.mjs'
// error policy: merged updates apply atomically (nothing applied) for set-set, delete-set and type conflicts
const scenarios = [
  ['set-set', m => m.setAttr('k', 'b'), m => m.setAttr('k', 'c'), null],
  ['delete-set', m => m.deleteAttr('k'), m => m.setAttr('k', 'c'), m => m.setAttr('k', 'base')],
  ['type conflict', m => m.setAttr('k', new Y.Type()), m => m.setAttr('k', 'c'), null],
  ['subdoc conflict', m => m.setAttr('k', new Y.Doc()), m => m.setAttr('k', 'c'), null]
]
for (const [label, opB, opC, setup] of scenarios) {
  // B also writes a non-conflicting key and C writes another one, so a partial application would be visible
  const s = concurrent(setup, m => { opB(m); m.setAttr('onlyB', 'xb') }, m => { opC(m); m.setAttr('onlyC', 'xc') })
  const a = replica('error', s.base)
  const jsonBefore = JSON.stringify(a.get('m').toJSON())
  const svBefore = Array.from(sv(a)).join(',')
  const e = thrown(() => Y.applyUpdate(a, s.merged))
  if (!e) fail(`error policy, ${label}: applyUpdate of a merged update with a conflicting key 'k' did not throw`)
  if (!isMapConflictError(e)) fail(`error policy, ${label}: applyUpdate threw ${e.name}: ${e.message}; expected MapConflictError`)
  if (!Array.isArray(e.conflicts) || e.conflicts.length < 1) fail(`error policy, ${label}: err.conflicts should be a non-empty array, got ${short(e.conflicts)}`)
  const jsonAfter = JSON.stringify(a.get('m').toJSON())
  const svAfter = Array.from(sv(a)).join(',')
  if (jsonBefore !== jsonAfter || svBefore !== svAfter) {
    fail(`error policy, ${label}: update was partially applied; map before ${jsonBefore} after ${jsonAfter}`, `state vector before [${svBefore}] after [${svAfter}]`)
  }
  // the doc must still accept normal work
  const e2 = thrown(() => a.get('m').setAttr('after', 1))
  if (e2 || a.get('m').getAttr('after') !== 1) fail(`error policy, ${label}: doc not usable after rejected update (${e2 && e2.message})`)
}
// a non-conflicting update still applies in error mode
{
  const s = concurrent(null, m => m.setAttr('p', 1))
  const a = replica('error', s.base)
  const e = thrown(() => Y.applyUpdate(a, s.merged))
  if (e || a.get('m').getAttr('p') !== 1) fail(`error policy: a conflict-free update must apply normally (threw: ${e && e.message}; p=${a.get('m').getAttr('p')})`)
}
pass()
