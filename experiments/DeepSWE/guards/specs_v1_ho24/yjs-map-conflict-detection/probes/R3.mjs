import { Y, fail, pass, concurrent, replica, conflictsOf, hasKey, short } from './lib.mjs'
// merged update containing two concurrent set-set writes of one key
const { base, merged } = concurrent(null, m => m.setAttr('k', 'b'), m => m.setAttr('k', 'c'))
const a = replica('collect', base)
Y.applyUpdate(a, merged)
const cs = conflictsOf(a)
if (!hasKey(cs, 'k')) fail(`collect: applyUpdate(doc, Y.mergeUpdates([updateB, updateC])) where B and C both did setAttr('k', ...) concurrently recorded no conflict on 'k'`, `getMapConflicts() returned ${short(cs)}`)
// same with an existing base value
const s = concurrent(m => m.setAttr('k', 0), m => m.setAttr('k', 'b'), m => m.setAttr('k', 'c'))
const a2 = replica('collect', s.base)
Y.applyUpdate(a2, s.merged)
if (!hasKey(conflictsOf(a2), 'k')) fail(`collect: same scenario but 'k' already held 0 before the concurrent writes: no conflict recorded`)
pass()
