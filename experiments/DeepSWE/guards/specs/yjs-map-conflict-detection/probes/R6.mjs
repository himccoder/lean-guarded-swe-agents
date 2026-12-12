// conflicts involving Yjs types or subdocs are marked ambiguous
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, conflictsOf, localSetSet, mergedSetSet, fresh, short, ROOT } from './lib.mjs'
prep()
{ const d = mkDoc('collect'); needApi(d); if (localSetSet(d) || conflictsOf(d).length < 1) exit2('precondition: primitive set-set is not collected') }
const isAmb = c => c && (c.type === 'ambiguous' || c.ambiguous === true)
const check = (name, d) => {
  const cs = conflictsOf(d)
  if (!cs.some(c => c && c.key === 'k')) exit1(name + ': no conflict recorded for key "k"; got ' + short(cs))
  if (!cs.filter(c => c && c.key === 'k').some(isAmb)) exit1(name + ': conflict on "k" involves a Yjs type/subdoc and must have type === "ambiguous" or ambiguous === true; got ' + short(cs.map(c => ({ key: c.key, type: c.type, ambiguous: c.ambiguous }))))
}
{ const d = mkDoc('collect'); const e = localSetSet(d, new Y.Type(), new Y.Type()); if (e) exit2('type set threw: ' + e.message); check('local set-set of two Y.Type values', d) }
{ const d = mkDoc('collect'); const e = localSetSet(d, 1, new Y.Type()); if (e) exit2('type set threw: ' + e.message); check('local set-set of a primitive then a Y.Type', d) }
{
  const { merged } = mergedSetSet(() => new Y.Type(), 5)
  const C = fresh('collect')
  try { Y.applyUpdate(C, merged) } catch (e) { exit2('applyUpdate threw in collect mode: ' + e.message) }
  check('merged update: one client sets a Y.Type on "k", another sets 5', C)
}
{
  const d = mkDoc('collect')
  let e
  try { e = localSetSet(d, new Y.Doc(), new Y.Doc()) } catch (x) { exit2('subdoc scenario: ' + x.message) }
  if (e) exit2('subdoc set threw: ' + e.message)
  check('local set-set of two subdocs (new Y.Doc())', d)
}
ok()
