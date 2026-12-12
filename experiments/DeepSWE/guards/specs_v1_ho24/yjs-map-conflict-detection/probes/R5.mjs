import { Y, fail, pass, concurrent, replica, conflictsOf, hasKey, isAmbiguous, mkDoc, short } from './lib.mjs'
// conflicts involving a Yjs type or a subdoc are ambiguous (type === 'ambiguous' or ambiguous === true)
const check = (label, cs) => {
  const c = cs.find(c => c.key === 'k')
  if (!c) fail(`collect: ${label}: no conflict recorded for key 'k' (got ${short(cs)})`)
  if (!isAmbiguous(c)) fail(`collect: ${label}: conflict involves a Yjs type/subdoc so conflict.type must be 'ambiguous' or conflict.ambiguous true; got type=${short(c.type)} ambiguous=${short(c.ambiguous)}`)
}
const mergedCase = (label, opB, opC) => {
  const s = concurrent(null, opB, opC)
  const a = replica('collect', s.base); Y.applyUpdate(a, s.merged)
  check('merged update, ' + label, conflictsOf(a))
}
mergedCase('type vs primitive', m => m.setAttr('k', new Y.Type()), m => m.setAttr('k', 5))
mergedCase('type vs type', m => m.setAttr('k', new Y.Type()), m => m.setAttr('k', new Y.Type()))
mergedCase('subdoc vs primitive', m => m.setAttr('k', new Y.Doc()), m => m.setAttr('k', 5))
const local = (label, f) => {
  const d = mkDoc('collect'); const m = d.get('m')
  d.transact(() => f(m))
  check('same transaction, ' + label, conflictsOf(d))
}
local('primitive then type', m => { m.setAttr('k', 1); m.setAttr('k', new Y.Type()) })
local('subdoc then primitive', m => { m.setAttr('k', new Y.Doc()); m.setAttr('k', 1) })
pass()
