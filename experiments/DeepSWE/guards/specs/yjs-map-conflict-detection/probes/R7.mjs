// summary object
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, conflictsOf, short, ROOT } from './lib.mjs'
prep()
const d = mkDoc('collect'); needApi(d)
const plain = o => o !== null && typeof o === 'object' && !Array.isArray(o) && !(o instanceof Map) && [Object.prototype, null].includes(Object.getPrototypeOf(o))
const s0 = d.getMapConflictSummary()
const total = s => s.count !== undefined ? s.count : s.total
if (!s0 || total(s0) !== 0) exit1('with no conflicts, getMapConflictSummary() must report count/total 0; got ' + short(s0))
const m = d.get(ROOT)
try { d.transact(() => { m.setAttr('k', 1); m.setAttr('k', 2); m.setAttr('j', 1); m.setAttr('j', 2) }) } catch (e) { exit2('collect mode threw: ' + e.message) }
const s = d.getMapConflictSummary() // read the summary before the list
const cs = conflictsOf(d)
if (cs.length < 2) exit2('expected conflicts for both k and j, got ' + short(cs))
const bad = []
for (const f of ['byType', 'byKey', 'byParent', 'bySource']) {
  if (!plain(s[f])) bad.push(f + ' is not a plain object: ' + short(s[f]))
  else for (const [kk, v] of Object.entries(s[f])) if (typeof v !== 'number' || v < 1) bad.push(f + '[' + kk + '] is not a positive count: ' + short(v))
}
if (bad.length) exit1('summary shape: ' + bad.slice(0, 3).join('; '))
const t = total(s)
if (typeof t !== 'number' || t !== cs.length) exit1('summary.count/total should equal the number of conflicts (' + cs.length + '); got count=' + short(s.count) + ' total=' + short(s.total))
if (!(s.byKey.k >= 1) || !(s.byKey.j >= 1)) exit1('summary.byKey should count keys "k" and "j"; got ' + short(s.byKey))
for (const c of cs) {
  if (!(s.byType[c.type] >= 1)) exit1('summary.byType[' + short(c.type) + '] should be >= 1; byType=' + short(s.byType))
  if (!(s.bySource[c.source] >= 1)) exit1('summary.bySource[' + short(c.source) + '] should be >= 1; bySource=' + short(s.bySource))
}
if (Object.keys(s.byParent).length < 1) exit1('summary.byParent is empty although conflicts exist')
ok()
