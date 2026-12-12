import { Y, prep, exit1, exit2, ok, importError, mkDoc, localSetSet, short } from './lib.mjs'
if (Y === null) exit1('src/index.js fails to import: ' + String(importError() && importError().message).slice(0, 300))
const d = mkDoc('collect')
for (const f of ['getMapConflicts', 'getMapConflictSummary']) {
  if (typeof d[f] !== 'function') exit1('new Y.Doc({ mapConflictPolicy: "collect" }) has no method ' + f + '()')
}
const e = localSetSet(d)
if (e) exit1('in collect mode, setting key k twice in one transaction must not throw; threw: ' + e.message)
const c = d.getMapConflicts()
if (!Array.isArray(c) || c.length < 1) exit1('collect mode: two setAttr("k", ...) calls in one doc.transact() recorded no conflict; getMapConflicts() = ' + short(c))
const s = d.getMapConflictSummary()
if (!s || typeof s !== 'object') exit1('getMapConflictSummary() returned ' + short(s))
const em = mkDoc('error')
const err = localSetSet(em)
if (!err) exit1('error mode: two setAttr("k", ...) calls in one transaction did not throw')
ok()
