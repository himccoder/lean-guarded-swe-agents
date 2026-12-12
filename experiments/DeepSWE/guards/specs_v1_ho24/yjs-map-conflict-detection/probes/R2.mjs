import { Y, fail, pass, mkDoc, conflictsOf, hasKey, short } from './lib.mjs'
// delete-set on the same key in one transaction, collect policy (either order accepted)
const run = (name, f) => {
  const d = mkDoc('collect'); const m = d.get('m')
  m.setAttr('k', 1)
  d.transact(() => f(m))
  return conflictsOf(d)
}
const a = run('del-set', m => { m.deleteAttr('k'); m.setAttr('k', 2) })
const b = run('set-del', m => { m.setAttr('k', 2); m.deleteAttr('k') })
if (!hasKey(a, 'k') && !hasKey(b, 'k')) {
  fail(`collect: with k already set, transact(() => { m.deleteAttr('k'); m.setAttr('k', 2) }) recorded no conflict on key 'k' (got ${short(a)});`,
    `transact(() => { m.setAttr('k', 2); m.deleteAttr('k') }) recorded none either (got ${short(b)})`)
}
pass()
