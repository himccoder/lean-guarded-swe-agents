// no false positives: distinct keys, distinct parents, single writes (collect and error)
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, conflictsOf, attempt, short, ROOT } from './lib.mjs'
prep()
const cf = d => typeof d.getMapConflicts === 'function' ? conflictsOf(d) : []
for (const pol of ['collect', 'error']) {
  const d = mkDoc(pol)
  const m = d.get(ROOT); const n = d.get('n')
  const e = attempt(() => d.transact(() => {
    m.setAttr('a', 1); m.setAttr('b', 2); m.setAttr('c', new Y.Type())
    n.setAttr('a', 3) // same key name, different parent
  }))
  if (e) exit1(pol + ' mode: writes to distinct keys/parents in one transaction must not throw/conflict; threw ' + (e.name || '') + ': ' + String(e.message).slice(0, 120))
  const e2 = attempt(() => { m.setAttr('z', 1); m.deleteAttr('a') })
  if (e2) exit1(pol + ' mode: single writes/deletes in separate transactions threw ' + e2.message)
  if (pol === 'collect') {
    const cs = cf(d)
    if (cs.length) exit1('collect mode: no key was written twice, but conflicts were recorded: ' + short(cs.map(c => c.key)))
  }
  if (m.getAttr('a') !== undefined || m.getAttr('b') !== 2 || n.getAttr('a') !== 3) exit1(pol + ' mode: values not applied (a=' + short(m.getAttr('a')) + ', b=' + short(m.getAttr('b')) + ', n.a=' + short(n.getAttr('a')) + ')')
}
// merged update from two clients writing different keys
{
  const A = new Y.Doc(); const B = new Y.Doc()
  A.get(ROOT).setAttr('ka', 1); B.get(ROOT).setAttr('kb', 2)
  const merged = Y.mergeUpdates([Y.encodeStateAsUpdate(A), Y.encodeStateAsUpdate(B)])
  for (const pol of ['collect', 'error']) {
    const C = mkDoc(pol); C.get(ROOT)
    const e = attempt(() => Y.applyUpdate(C, merged))
    if (e) exit1(pol + ' mode: merged update writing different keys ("ka" and "kb") must apply; threw ' + e.message)
    if (C.get(ROOT).getAttr('ka') !== 1 || C.get(ROOT).getAttr('kb') !== 2) exit1(pol + ' mode: merged update with distinct keys not applied')
    if (pol === 'collect' && cf(C).length) exit1('collect mode: merged update with distinct keys recorded conflicts ' + short(cf(C).map(c => c.key)))
  }
}
ok()
