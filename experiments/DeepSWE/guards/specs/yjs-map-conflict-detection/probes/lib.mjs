// Shared helpers for yjs-map-conflict-detection probes. Exit 1 = violation, exit 2 = scenario could not be built.
import path from 'node:path'
import { pathToFileURL } from 'node:url'

export let Y = null
let importErr = null
try {
  Y = await import(pathToFileURL(path.join(process.cwd(), 'src/index.js')).href)
} catch (e) {
  importErr = e
}
process.on('uncaughtException', e => { console.log('cannot evaluate: probe crashed: ' + String(e && e.stack || e).split('\n').slice(0, 3).join(' | ')); process.exit(2) })
process.on('unhandledRejection', e => { console.log('cannot evaluate: unhandled rejection: ' + String(e && e.message || e)); process.exit(2) })
export const importError = () => importErr

export const out = (...a) => console.log(...a)
export const exit1 = (...msg) => { console.log(msg.join(' ')); process.exit(1) }
export const exit2 = (...msg) => { console.log('cannot evaluate: ' + msg.join(' ')); process.exit(2) }
export const ok = () => process.exit(0)

export const prep = () => {
  if (Y === null) exit2('src/index.js failed to import: ' + String(importErr && importErr.message).slice(0, 200))
}
export const short = v => { try { return JSON.stringify(v, (k, x) => typeof x === 'bigint' ? String(x) : x).slice(0, 200) } catch (e) { return String(v) } }

export const mkDoc = (policy, extra = {}) => policy === undefined ? new Y.Doc(extra) : new Y.Doc({ mapConflictPolicy: policy, ...extra })
// the interface under test must exist for a scenario to be buildable
export const needApi = doc => {
  for (const f of ['getMapConflicts', 'getMapConflictSummary']) {
    if (typeof doc[f] !== 'function') exit2('doc.' + f + ' is not a function')
  }
}
export const conflictsOf = doc => {
  let c
  try { c = doc.getMapConflicts() } catch (e) { exit2('getMapConflicts() threw: ' + e.message) }
  if (!Array.isArray(c)) exit1('getMapConflicts() returned ' + short(c) + ', expected an array of conflict objects')
  return c
}
export const isConflictError = e => !!e && (e.name === 'MapConflictError' || (e.constructor && e.constructor.name === 'MapConflictError') || (Y.MapConflictError && e instanceof Y.MapConflictError))

// run f; return the thrown error or null
export const attempt = f => { try { f() } catch (e) { return e } return null }

export const ROOT = 'm'
// ---- scenarios ----
// local: two writes to key k inside one transaction on a doc with the given policy
export const localSetSet = (doc, v1 = 1, v2 = 2, key = 'k') => {
  const m = doc.get(ROOT)
  return attempt(() => doc.transact(() => { m.setAttr(key, v1); m.setAttr(key, v2) }))
}
// local: key exists (committed in an earlier transaction), then delete + set in one transaction
export const localDeleteSet = (doc, key = 'k') => {
  const m = doc.get(ROOT)
  const e0 = attempt(() => m.setAttr(key, 0))
  if (e0) exit2('plain setAttr threw in a doc with this policy: ' + e0.message)
  return attempt(() => doc.transact(() => { m.deleteAttr(key); m.setAttr(key, 2) }))
}
// merged: two concurrent writers (A, B) of key k (plus an unrelated key 'other' by A). Returns {merged, uA, uB}
export const mergedSetSet = (vA = 1, vB = 2) => {
  const A = new Y.Doc(); const B = new Y.Doc()
  const a = A.get(ROOT); const b = B.get(ROOT)
  a.setAttr('k', typeof vA === 'function' ? vA() : vA)
  a.setAttr('other', 'x')
  b.setAttr('k', typeof vB === 'function' ? vB() : vB)
  const uA = Y.encodeStateAsUpdate(A); const uB = Y.encodeStateAsUpdate(B)
  return { base: null, merged: Y.mergeUpdates([uA, uB]), uA, uB }
}
// merged delete-set: base has k=0 (shared); A deletes k, B sets k concurrently; other key written by B
export const mergedDeleteSet = () => {
  const A = new Y.Doc(); const B = new Y.Doc()
  A.get(ROOT).setAttr('k', 0)
  const base = Y.encodeStateAsUpdate(A)
  Y.applyUpdate(B, base)
  const ups = { A: [], B: [] }
  A.on('update', u => ups.A.push(u)); B.on('update', u => ups.B.push(u))
  A.get(ROOT).deleteAttr('k')
  B.get(ROOT).setAttr('k', 2)
  B.get(ROOT).setAttr('other', 'x')
  if (ups.A.length !== 1 || ups.B.length < 1) exit2('could not capture concurrent updates')
  return { base, merged: Y.mergeUpdates([ups.A[0], ...ups.B]), uA: ups.A[0], uB: Y.mergeUpdates(ups.B) }
}
export const fresh = (policy, base) => {
  const C = mkDoc(policy)
  C.get(ROOT)
  if (base) Y.applyUpdate(C, base)
  return C
}
export const get = (doc, k) => doc.get(ROOT).getAttr(k)
