import { Y, fail, pass, mkDoc, thrown, isMapConflictError, short } from './lib.mjs'
// error policy: conflicting writes in one transaction throw MapConflictError exposing err.conflicts
const check = (label, e) => {
  if (!e) fail(`error policy: ${label} did not throw`)
  if (!isMapConflictError(e)) fail(`error policy: ${label} threw ${e && e.name}: ${e && e.message}; expected MapConflictError`)
  if (!Array.isArray(e.conflicts) || e.conflicts.length < 1) fail(`error policy: ${label}: MapConflictError.conflicts should be a non-empty array, got ${short(e.conflicts)}`)
  if (!e.conflicts.some(c => c.key === 'k')) fail(`error policy: ${label}: err.conflicts has no entry with key 'k': ${short(e.conflicts)}`)
}
{
  const d = mkDoc('error'); const m = d.get('m')
  check("transact(() => { m.setAttr('k',1); m.setAttr('k',2) })", thrown(() => d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2) })))
}
{
  const d = mkDoc('error'); const m = d.get('m')
  m.setAttr('k', 0)
  const e1 = thrown(() => d.transact(() => { m.deleteAttr('k'); m.setAttr('k', 2) }))
  const d2 = mkDoc('error'); const m2 = d2.get('m'); m2.setAttr('k', 0)
  const e2 = thrown(() => d2.transact(() => { m2.setAttr('k', 2); m2.deleteAttr('k') }))
  check('delete-set or set-delete on the same key in one transaction', e1 || e2)
}
{
  const d = mkDoc('error'); const m = d.get('m')
  check("transact(() => { m.setAttr('k', new Y.Type()); m.setAttr('k', 1) })", thrown(() => d.transact(() => { m.setAttr('k', new Y.Type()); m.setAttr('k', 1) })))
}
// doc stays usable afterwards
{
  const d = mkDoc('error'); const m = d.get('m')
  thrown(() => d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2) }))
  const e = thrown(() => m.setAttr('z', 9))
  if (e) fail(`error policy: after a MapConflictError a normal setAttr('z', 9) threw ${e.message}`)
  if (m.getAttr('z') !== 9) fail(`error policy: after a MapConflictError setAttr('z', 9) was not applied`)
}
pass()
