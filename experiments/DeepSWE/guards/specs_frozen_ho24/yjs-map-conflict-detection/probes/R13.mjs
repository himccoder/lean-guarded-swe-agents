import { Y, fail, pass, mkDoc, concurrent, replica, conflictsOf, short } from './lib.mjs'
// collect policy must not block or change how updates apply: same result as allow, and update events still fire
const s = concurrent(m => m.setAttr('k', 0), m => { m.setAttr('k', 'b'); m.setAttr('xb', 1) }, m => { m.setAttr('k', 'c'); m.setAttr('xc', 2) })
const ref = replica('allow', s.base); Y.applyUpdate(ref, s.merged)
const a = replica('collect', s.base)
let updates = 0
a.on('update', () => updates++)
Y.applyUpdate(a, s.merged)
conflictsOf(a)
const j = JSON.stringify(a.get('m').toJSON()); const r = JSON.stringify(ref.get('m').toJSON())
if (j !== r) fail(`collect: merged update result ${j} differs from allow-mode result ${r}`)
if (updates !== 1) fail(`collect: expected the 'update' event to fire once for the applied update, fired ${updates} times`)
const d = mkDoc('collect'); const m = d.get('m')
d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2) })
if (m.getAttr('k') !== 2) fail(`collect: the last write in a transaction should win; k=${short(m.getAttr('k'))}, expected 2`)
// replicas with different policies converge to the same state
const b = replica('allow', s.base); Y.applyUpdate(b, s.merged)
const a2 = replica('collect', s.base); Y.applyUpdate(a2, s.merged)
if (JSON.stringify(a2.get('m').toJSON()) !== JSON.stringify(b.get('m').toJSON())) fail(`collect and allow replicas diverged after the same update`)
pass()
