// error mode, merged updates: throws MapConflictError and applies atomically (set-set, delete-set, types)
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, mergedSetSet, mergedDeleteSet, fresh, get, isConflictError, attempt, short } from './lib.mjs'
prep()
needApi(mkDoc('error'))
const scenarios = [
  ['set-set', () => mergedSetSet()],
  ['set-set of Yjs types', () => mergedSetSet(() => new Y.Type(), 'x')],
  ['delete-set', () => mergedDeleteSet()]
]
for (const [name, mk] of scenarios) {
  const { base, merged } = mk()
  const C = fresh('error', base)
  const sv0 = Buffer.from(Y.encodeStateVector(C)).toString('hex')
  const k0 = get(C, 'k')
  const e = attempt(() => Y.applyUpdate(C, merged))
  if (!e) exit1('error mode: applying merged update with ' + name + ' conflict on "k" did not throw')
  if (!isConflictError(e)) exit1('error mode ' + name + ': expected MapConflictError, got ' + e.name + ': ' + String(e.message).slice(0, 100))
  if (!Array.isArray(e.conflicts) || e.conflicts.length < 1) exit1('error.conflicts must be a non-empty array; got ' + short(e.conflicts))
  const sv1 = Buffer.from(Y.encodeStateVector(C)).toString('hex')
  if (sv1 !== sv0 || get(C, 'other') !== undefined || get(C, 'k') !== k0) {
    exit1('error mode ' + name + ': update must apply atomically (nothing applied when it throws), but after the throw getAttr("other")=' + short(get(C, 'other')) + ' getAttr("k")=' + short(get(C, 'k')) + ' (before: ' + short(k0) + ') state vector changed=' + (sv1 !== sv0))
  }
}
ok()
