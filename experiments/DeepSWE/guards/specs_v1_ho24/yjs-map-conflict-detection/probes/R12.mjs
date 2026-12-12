import { Y, fail, pass, mkDoc, concurrent, replica, conflictsOf, short } from './lib.mjs'
// source: local writes -> 'local', writes that all arrive in a remote update -> 'remote'
const d = mkDoc('collect'); const m = d.get('m')
d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2) })
const c1 = conflictsOf(d).find(c => c.key === 'k')
if (!c1) fail(`collect: same-transaction set-set recorded no conflict`)
if (c1.source !== 'local') fail(`conflict between two writes made locally in one transaction: expected source 'local', got ${short(c1.source)}`)
const s = concurrent(null, m => m.setAttr('k', 'b'), m => m.setAttr('k', 'c'))
const a = replica('collect', s.base); Y.applyUpdate(a, s.merged)
const c2 = conflictsOf(a).find(c => c.key === 'k')
if (!c2) fail(`collect: merged set-set recorded no conflict`)
if (c2.source !== 'remote') fail(`conflict between two writes that both arrive in a remote merged update: expected source 'remote', got ${short(c2.source)}`)
pass()
