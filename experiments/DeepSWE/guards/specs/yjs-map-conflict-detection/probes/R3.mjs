// collect + merged update: set-set and delete-set from concurrent writers
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, conflictsOf, mergedSetSet, mergedDeleteSet, fresh, get, short } from './lib.mjs'
prep()
needApi(mkDoc('collect'))
const SRC = ['local', 'remote', 'mixed']
{
  const { merged } = mergedSetSet()
  const C = fresh('collect')
  try { Y.applyUpdate(C, merged) } catch (e) { exit1('collect mode: applying a merged update with concurrent set-set on "k" threw ' + e.message) }
  const cs = conflictsOf(C)
  const c = cs.find(x => x && x.key === 'k')
  if (!c) exit1('collect mode: merged update where two clients each set key "k" -> no conflict with key "k"; got ' + short(cs))
  if (!SRC.includes(c.source)) exit1('conflict.source must be local, remote or mixed; got ' + short(c.source))
  if (get(C, 'other') !== 'x' || get(C, 'k') === undefined) exit1('collect mode must apply the update normally: k=' + short(get(C, 'k')) + ' other=' + short(get(C, 'other')))
}
{
  const { base, merged } = mergedDeleteSet()
  const C = fresh('collect', base)
  try { Y.applyUpdate(C, merged) } catch (e) { exit1('collect mode: applying a merged update with delete-set on "k" threw ' + e.message) }
  const cs = conflictsOf(C)
  const c = cs.find(x => x && x.key === 'k')
  if (!c) exit1('collect mode: merged update where one client deletes "k" and another sets "k" -> no conflict with key "k"; got ' + short(cs))
  if (!SRC.includes(c.source)) exit1('conflict.source must be local, remote or mixed; got ' + short(c.source))
}
ok()
