import { Y, fail, pass, concurrent, replica, conflictsOf, hasKey, short } from './lib.mjs'
// merged update containing a delete of k and a concurrent set of k
const s = concurrent(m => m.setAttr('k', 1), m => m.deleteAttr('k'), m => m.setAttr('k', 2))
const a = replica('collect', s.base)
Y.applyUpdate(a, s.merged)
const cs = conflictsOf(a)
if (!hasKey(cs, 'k')) fail(`collect: applyUpdate of mergeUpdates([B: deleteAttr('k'), C: setAttr('k', 2)]) on a doc where k=1 recorded no conflict on 'k'`, `getMapConflicts() returned ${short(cs)}`)
// order of updates in the merge must not matter
const a2 = replica('collect', s.base)
Y.applyUpdate(a2, Y.mergeUpdates([s.updates[1], s.updates[0]]))
if (!hasKey(conflictsOf(a2), 'k')) fail(`collect: same merge with the two updates passed in the opposite order recorded no conflict on 'k'`)
pass()
