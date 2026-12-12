// collect + local set-set and delete-set detection (and the writes still apply)
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, conflictsOf, localSetSet, localDeleteSet, get, short } from './lib.mjs'
prep()
{
  const d = mkDoc('collect'); needApi(d)
  const e = localSetSet(d)
  if (e) exit1('collect mode: set-set on key "k" in one transaction threw ' + e.message + ' (collect must only record)')
  const cs = conflictsOf(d)
  if (!cs.some(c => c && c.key === 'k')) exit1('collect mode: setAttr("k",1); setAttr("k",2) in one transaction -> no conflict with key "k"; got ' + short(cs))
  if (get(d, 'k') !== 2) exit1('collect mode must not block writes: expected getAttr("k") === 2 after set-set, got ' + short(get(d, 'k')))
}
{
  const d = mkDoc('collect'); needApi(d)
  const e = localDeleteSet(d)
  if (e) exit1('collect mode: deleteAttr("k") then setAttr("k",2) in one transaction threw ' + e.message)
  const cs = conflictsOf(d)
  if (!cs.some(c => c && c.key === 'k')) exit1('collect mode: deleteAttr("k"); setAttr("k",2) in one transaction (k existed) -> no conflict with key "k"; got ' + short(cs))
  if (get(d, 'k') !== 2) exit1('collect mode must not block writes: expected getAttr("k") === 2 after delete+set, got ' + short(get(d, 'k')))
}
ok()
