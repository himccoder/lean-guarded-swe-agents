import { Y, fail, pass, mkDoc, conflictsOf, short } from './lib.mjs'
// getMapConflictSummary(): byType/byKey/byParent/bySource plain objects of counts + count|total
const d = mkDoc('collect'); const root = d.get('m')
const nested = root.setAttr('n', new Y.Type())
d.transact(() => { root.setAttr('k', 1); root.setAttr('k', 2); nested.setAttr('k', 'a'); nested.setAttr('k', 'b') })
const cs = conflictsOf(d)
const sum = d.getMapConflictSummary()
if (!sum || typeof sum !== 'object') fail(`getMapConflictSummary() should return an object, got ${short(sum)}`)
const plain = o => o && typeof o === 'object' && !(o instanceof Map) && !Array.isArray(o)
for (const f of ['byType', 'byKey', 'byParent', 'bySource']) {
  if (!plain(sum[f])) fail(`summary.${f} should be a plain object mapping strings to counts, got ${short(sum[f])}`)
  const vals = Object.values(sum[f])
  if (vals.length === 0 || !vals.every(v => Number.isInteger(v) && v > 0)) fail(`summary.${f} should hold positive integer counts, got ${short(sum[f])}`)
  const total = vals.reduce((a, b) => a + b, 0)
  if (total !== cs.length) fail(`summary.${f} counts add up to ${total} but getMapConflicts() has ${cs.length} conflicts (${short(sum[f])})`)
}
const n = sum.count ?? sum.total
if (n !== cs.length) fail(`summary.count/total is ${short(n)}, expected ${cs.length} (number of conflicts)`)
if (cs.length !== 2) fail(`expected 2 conflicts (key 'k' in root map and in nested map), got ${cs.length}: ${short(cs.map(c => c.key))}`)
if (sum.byKey.k !== 2) fail(`summary.byKey['k'] should be 2, got ${short(sum.byKey)}`)
if (Object.keys(sum.byParent).length !== 2) fail(`summary.byParent should have 2 entries (root map and nested map), got ${short(sum.byParent)}`)
for (const c of cs) {
  if (sum.byType[c.type] !== cs.filter(x => x.type === c.type).length) fail(`summary.byType[${short(c.type)}] does not match conflicts: ${short(sum.byType)}`)
  if (sum.bySource[c.source] !== cs.filter(x => x.source === c.source).length) fail(`summary.bySource[${short(c.source)}] does not match: ${short(sum.bySource)}`)
}
// empty summary
const e = mkDoc('collect').getMapConflictSummary()
if (!e || !plain(e.byType) || !plain(e.byKey) || !plain(e.byParent) || !plain(e.bySource)) fail(`summary of a doc without conflicts must still have plain-object byType/byKey/byParent/bySource, got ${short(e)}`)
if ((e.count ?? e.total) !== 0) fail(`summary of a doc without conflicts: count/total should be 0, got ${short(e)}`)
pass()
