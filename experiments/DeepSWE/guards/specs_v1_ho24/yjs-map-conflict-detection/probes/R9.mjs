import { Y, fail, pass, mkDoc, concurrent, replica, thrown, short } from './lib.mjs'
// allow policy (and default when no option given): nothing blocked or collected, updates apply normally
const s = concurrent(m => m.setAttr('k', 0), m => { m.setAttr('k', 'b'); m.setAttr('xb', 1) }, m => { m.setAttr('k', 'c'); m.deleteAttr('k'); m.setAttr('xc', 2) })
const ref = replica(undefined, s.base)
Y.applyUpdate(ref, s.merged)
const refJson = JSON.stringify(ref.get('m').toJSON())
if (!refJson.includes('xb') || !refJson.includes('xc')) fail(`default doc: merged update not applied, got ${refJson}`)
for (const policy of ['allow', undefined]) {
  const name = policy === undefined ? 'no mapConflictPolicy option' : "mapConflictPolicy: 'allow'"
  const a = replica(policy, s.base)
  const e = thrown(() => Y.applyUpdate(a, s.merged))
  if (e) fail(`${name}: applyUpdate of a merged update with conflicting writes threw ${e.name}: ${e.message}`)
  const j = JSON.stringify(a.get('m').toJSON())
  if (j !== refJson) fail(`${name}: merged result ${j} differs from default result ${refJson}`)
  if (typeof a.getMapConflicts === 'function') {
    const c = a.getMapConflicts()
    if (Array.isArray(c) && c.length) fail(`${name}: nothing should be collected, getMapConflicts() returned ${short(c)}`)
  }
  const d = mkDoc(policy); const m = d.get('m')
  const e2 = thrown(() => d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2); m.deleteAttr('k'); m.setAttr('k', new Y.Type()); m.setAttr('k', 3) }))
  if (e2) fail(`${name}: repeated writes to one key in one transaction threw ${e2.message}`)
  if (m.getAttr('k') !== 3) fail(`${name}: last write in a transaction should win; k=${short(m.getAttr('k'))}, expected 3`)
}
pass()
