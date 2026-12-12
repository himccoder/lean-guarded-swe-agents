// error mode, local transactions
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, localSetSet, localDeleteSet, isConflictError, short } from './lib.mjs'
prep()
needApi(mkDoc('error'))
for (const [name, run] of [['set-set', localSetSet], ['delete-set', localDeleteSet]]) {
  const d = mkDoc('error')
  const e = run(d)
  if (!e) exit1('error mode: ' + name + ' on key "k" in one transaction did not throw')
  if (!isConflictError(e)) exit1('error mode ' + name + ': expected MapConflictError, got ' + e.name + ': ' + String(e.message).slice(0, 100))
  if (!Array.isArray(e.conflicts) || e.conflicts.length < 1) exit1('MapConflictError.conflicts must be a non-empty array; got ' + short(e.conflicts))
  if (!e.conflicts.some(c => c && c.key === 'k')) exit1('MapConflictError.conflicts has no entry with key "k": ' + short(e.conflicts))
}
ok()
