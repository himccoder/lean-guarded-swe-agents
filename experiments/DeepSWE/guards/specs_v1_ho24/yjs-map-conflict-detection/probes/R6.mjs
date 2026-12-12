import { Y, fail, pass, concurrent, replica, conflictsOf, isAmbiguous, mkDoc, short } from './lib.mjs'
// plain-value conflicts are not ambiguous
const d = mkDoc('collect'); const m = d.get('m')
d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2) })
let c = conflictsOf(d).find(c => c.key === 'k')
if (!c) fail(`collect: plain set-set in one transaction recorded no conflict`)
if (isAmbiguous(c)) fail(`collect: conflict between two plain numbers (1 and 2) must not be ambiguous; got type=${short(c.type)} ambiguous=${short(c.ambiguous)}`)
const s = concurrent(null, m => m.setAttr('k', 'b'), m => m.setAttr('k', 'c'))
const a = replica('collect', s.base); Y.applyUpdate(a, s.merged)
c = conflictsOf(a).find(c => c.key === 'k')
if (!c) fail(`collect: merged plain set-set recorded no conflict`)
if (isAmbiguous(c)) fail(`collect: merged conflict between two plain strings must not be ambiguous; got type=${short(c.type)} ambiguous=${short(c.ambiguous)}`)
pass()
