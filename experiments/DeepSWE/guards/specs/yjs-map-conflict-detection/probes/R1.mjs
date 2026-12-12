// collect + local set-set: conflict object shape
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, conflictsOf, localSetSet, short } from './lib.mjs'
prep()
const d = mkDoc('collect'); needApi(d)
const e = localSetSet(d)
if (e) exit2('collect mode threw on set-set: ' + e.message)
const cs = conflictsOf(d)
if (cs.length < 1) exit2('no conflict collected for set-set (see R2)')
const c = cs.find(x => x && x.key === 'k')
if (!c) exit1('no conflict has key "k"; conflicts = ' + short(cs))
const bad = []
if (!('parentId' in c) || c.parentId === undefined || c.parentId === null) bad.push('parentId missing')
if (typeof c.type !== 'string' || c.type === '') bad.push('type is not a non-empty string: ' + short(c.type))
if (c.source !== 'local') bad.push('source should be "local" for writes made by this doc, got ' + short(c.source))
if (typeof c.message !== 'string') bad.push('top-level message is not a string: ' + short(c.message))
if (!Array.isArray(c.writes) || c.writes.length < 1) bad.push('writes is not a non-empty array: ' + short(c.writes))
else c.writes.forEach((w, i) => { if (!w || !w.snapshot || typeof w.snapshot.summary !== 'string' || w.snapshot.summary === '') bad.push('writes[' + i + '].snapshot.summary is not a non-empty string: ' + short(w)) })
const r = c.resolution
if (!r || typeof r !== 'object') bad.push('resolution is not an object: ' + short(r))
else {
  if (!('winner' in r)) bad.push('resolution.winner missing')
  if (typeof r.strategy !== 'string') bad.push('resolution.strategy is not a string: ' + short(r.strategy))
  if (typeof r.deterministic !== 'boolean') bad.push('resolution.deterministic is not a boolean: ' + short(r.deterministic))
}
if (bad.length) exit1('conflict object for set-set on key "k" is malformed: ' + bad.slice(0, 4).join('; '))
ok()
