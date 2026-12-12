import { Y, fail, pass, mkDoc, concurrent, replica, conflictsOf, short } from './lib.mjs'
// shape of every conflict object
const validate = (label, cs) => {
  if (!cs.length) fail(`${label}: no conflict recorded`)
  for (const c of cs) {
    const bad = m => fail(`${label}: conflict.${m}`, `conflict = ${short(c)}`)
    if (typeof c.key !== 'string') bad(`key should be a string`)
    if (!('parentId' in c) || c.parentId === undefined) bad(`parentId missing`)
    if (typeof c.type !== 'string' || !c.type) bad(`type should be a non-empty string`)
    if (!['local', 'remote', 'mixed'].includes(c.source)) bad(`source should be local|remote|mixed, got ${short(c.source)}`)
    if (typeof c.message !== 'string' || !c.message) bad(`message should be a non-empty top-level string`)
    if (!Array.isArray(c.writes) || c.writes.length < 1) bad(`writes should be a non-empty array`)
    for (const w of c.writes) if (!w || !w.snapshot || typeof w.snapshot.summary !== 'string' || !w.snapshot.summary) bad(`every write needs snapshot.summary as a non-empty string; got write ${short(w)}`)
    const r = c.resolution
    if (!r || typeof r !== 'object') bad(`resolution object missing`)
    if (!('winner' in r) || r.winner === undefined) bad(`resolution.winner missing`)
    if (typeof r.strategy !== 'string') bad(`resolution.strategy should be a string`)
    if (typeof r.deterministic !== 'boolean') bad(`resolution.deterministic should be a boolean`)
  }
}
{ const d = mkDoc('collect'); const m = d.get('m'); d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2) }); validate('same-transaction set-set', conflictsOf(d)) }
{ const d = mkDoc('collect'); const m = d.get('m'); m.setAttr('k', 1); d.transact(() => { m.deleteAttr('k'); m.setAttr('k', 2) }); validate('same-transaction delete-set', conflictsOf(d)) }
{ const s = concurrent(null, m => m.setAttr('k', 'b'), m => m.setAttr('k', 'c')); const a = replica('collect', s.base); Y.applyUpdate(a, s.merged); validate('merged set-set', conflictsOf(a)) }
{ const s = concurrent(m => m.setAttr('k', 1), m => m.deleteAttr('k'), m => m.setAttr('k', 'c')); const a = replica('collect', s.base); Y.applyUpdate(a, s.merged); validate('merged delete-set', conflictsOf(a)) }
{ const s = concurrent(null, m => m.setAttr('k', new Y.Type()), m => m.setAttr('k', 'c')); const a = replica('collect', s.base); Y.applyUpdate(a, s.merged); validate('merged type conflict', conflictsOf(a)) }
pass()
