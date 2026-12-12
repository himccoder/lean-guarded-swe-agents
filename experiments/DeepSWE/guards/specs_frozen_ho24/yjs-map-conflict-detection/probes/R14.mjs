import { Y, fail, pass, mkDoc, concurrent, replica, conflictsOf, thrown, short } from './lib.mjs'
// no false positives: distinct keys, sequential transactions, causally ordered updates are NOT conflicts
const d = mkDoc('collect'); const m = d.get('m')
d.transact(() => { m.setAttr('a', 1); m.setAttr('b', 2) })
m.setAttr('a', 3)           // later transaction overwriting a key
m.deleteAttr('b')
m.setAttr('b', 4)
let cs = conflictsOf(d)
if (cs.length) fail(`collect: writes to distinct keys / in separate transactions are not conflicts, but getMapConflicts() returned ${short(cs.map(c => c.key))}`)
// different keys concurrently
const s = concurrent(null, m => m.setAttr('p', 'b'), m => m.setAttr('q', 'c'))
const a = replica('collect', s.base); Y.applyUpdate(a, s.merged)
cs = conflictsOf(a)
if (cs.length) fail(`collect: merged update where B wrote 'p' and C wrote 'q' (different keys) is not a conflict; got ${short(cs.map(c => c.key))}`)
// causal chain: B sets k, A receives it, A overwrites k, B receives that: no concurrency
const x = mkDoc('error'); const y = mkDoc('error')
const mx = x.get('m'); const my = y.get('m')
x.on('update', (u, o) => { if (o !== 'r') Y.applyUpdate(y, u, 'r') })
y.on('update', (u, o) => { if (o !== 'r') Y.applyUpdate(x, u, 'r') })
const e1 = thrown(() => { mx.setAttr('k', 1) })
const e2 = thrown(() => { my.setAttr('k', 2) })
const e3 = thrown(() => { mx.deleteAttr('k') })
if (e1 || e2 || e3) fail(`error policy: sequential, causally ordered writes to key 'k' on two replicas threw ${(e1 || e2 || e3).message}`)
pass()
