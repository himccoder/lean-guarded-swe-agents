// allow policy and default: nothing blocked or collected; updates apply normally
import { Y, prep, exit1, exit2, ok, mkDoc, needApi, localSetSet, localDeleteSet, mergedSetSet, mergedDeleteSet, fresh, get, short } from './lib.mjs'
prep()
needApi(mkDoc('allow'))
for (const [label, pol] of [['allow', 'allow'], ['no policy given (default)', undefined]]) {
  const total = s => s.count !== undefined ? s.count : s.total
  const chk = (d, what) => {
    const cs = d.getMapConflicts()
    if (Array.isArray(cs) && cs.length) exit1(label + ': conflicts must not be collected; ' + what + ' recorded ' + short(cs).slice(0, 150))
  }
  let d = mkDoc(pol)
  let e = localSetSet(d)
  if (e) exit1(label + ': set-set in one transaction must not throw; threw ' + e.message)
  if (get(d, 'k') !== 2) exit1(label + ': expected getAttr("k") === 2 after set-set, got ' + short(get(d, 'k')))
  chk(d, 'local set-set')
  d = mkDoc(pol)
  e = localDeleteSet(d)
  if (e) exit1(label + ': delete-set in one transaction must not throw; threw ' + e.message)
  if (get(d, 'k') !== 2) exit1(label + ': expected getAttr("k") === 2 after delete+set, got ' + short(get(d, 'k')))
  chk(d, 'local delete-set')
  for (const mk of [mergedSetSet, mergedDeleteSet]) {
    const { base, merged } = mk()
    const C = fresh(pol, base)
    try { Y.applyUpdate(C, merged) } catch (x) { exit1(label + ': merged update must apply normally; applyUpdate threw ' + x.message) }
    if (get(C, 'other') !== 'x' || get(C, 'k') === undefined) exit1(label + ': merged update not applied normally: k=' + short(get(C, 'k')) + ' other=' + short(get(C, 'other')))
    chk(C, 'merged update')
  }
}
ok()
