import { Y, fail, pass, replica, conflictsOf, hasKey, short } from './lib.mjs'
// recommended reading: a local write concurrent with a remote update writing the same key is also a conflict (source mixed or remote)
const s = (() => {
  const d0 = new Y.Doc(); const base = Y.encodeStateAsUpdate(d0)
  const b = new Y.Doc(); Y.applyUpdate(b, base); b.get('m').setAttr('k', 'remote')
  return { base, ub: Y.encodeStateAsUpdate(b) }
})()
const a = replica('collect', s.base)
a.get('m').setAttr('k', 'local')
Y.applyUpdate(a, s.ub)
const cs = conflictsOf(a)
if (!hasKey(cs, 'k')) fail(`collect: doc A did setAttr('k','local'), then applied remote update from B that concurrently did setAttr('k','remote'): no conflict recorded`, `getMapConflicts() returned ${short(cs)}`)
const c = cs.find(c => c.key === 'k')
if (!['mixed', 'remote'].includes(c.source)) fail(`that conflict has source ${short(c.source)}; expected 'mixed' (or 'remote')`)
pass()
