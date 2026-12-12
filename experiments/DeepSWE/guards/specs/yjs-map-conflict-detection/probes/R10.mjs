// (ambiguous) writes to the same key in SEPARATE transactions are not conflicts
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, conflictsOf, attempt, short, ROOT } from './lib.mjs'
prep()
const cf = d => typeof d.getMapConflicts === 'function' ? conflictsOf(d) : []
for (const pol of ['collect', 'error']) {
  const d = mkDoc(pol); const m = d.get(ROOT)
  const e = attempt(() => { m.setAttr('k', 1); m.setAttr('k', 2); m.deleteAttr('k'); m.setAttr('k', 3) })
  if (e) exit1(pol + ' mode: sequential writes to key "k", each in its own transaction, threw ' + e.message + ' (conflicts are defined within one transaction or merged update)')
  if (m.getAttr('k') !== 3) exit1(pol + ' mode: expected getAttr("k") === 3, got ' + short(m.getAttr('k')))
  if (pol === 'collect' && cf(d).length) exit1('collect mode: sequential writes in separate transactions recorded conflicts ' + short(cf(d).length) + ' (text: conflicts are within the same transaction or merged update)')
}
ok()
