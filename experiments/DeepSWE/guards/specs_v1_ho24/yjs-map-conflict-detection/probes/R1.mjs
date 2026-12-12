import { Y, fail, pass, mkDoc, conflictsOf, hasKey, short } from './lib.mjs'
// set-set on the same key in one transaction, collect policy
const d = mkDoc('collect')
const m = d.get('m')
d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2); m.setAttr('other', 3) })
const cs = conflictsOf(d)
if (!hasKey(cs, 'k')) fail(`collect: ydoc.transact(() => { m.setAttr('k',1); m.setAttr('k',2) }) should record a conflict with key 'k'`, `getMapConflicts() returned ${short(cs)}`)
if (hasKey(cs, 'other')) fail(`collect: key 'other' was written once and must not be reported as a conflict`)
// first write in a fresh transaction on an empty map is still a conflict if the same key is written twice
const d2 = mkDoc('collect'); const m2 = d2.get('m2')
d2.transact(() => { m2.setAttr('a', 'x'); m2.setAttr('a', 'y') })
if (!hasKey(conflictsOf(d2), 'a')) fail(`collect: two setAttr('a', ...) in one transaction on a previously empty map recorded no conflict`)
pass()
