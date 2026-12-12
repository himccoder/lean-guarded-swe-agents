import * as Y from '/app/src/index.js'
export { Y }

export const fail = (...lines) => { console.log(lines.join('\n')); process.exit(1) }
export const pass = () => process.exit(0)
export const short = v => { try { const s = JSON.stringify(v); return s && s.length > 160 ? s.slice(0, 160) + '...' : s } catch (e) { return String(v) } }

export const mkDoc = policy => policy === undefined ? new Y.Doc() : new Y.Doc({ mapConflictPolicy: policy })
export const sv = d => Y.encodeStateVector(d)
export const full = d => Y.encodeStateAsUpdate(d)

/** require the collect-mode interface to exist */
export const needApi = d => {
  for (const f of ['getMapConflicts', 'getMapConflictSummary']) {
    if (typeof d[f] !== 'function') fail(`Y.Doc({ mapConflictPolicy: 'collect' }) has no ${f}() method`)
  }
}
export const conflictsOf = d => {
  needApi(d)
  const c = d.getMapConflicts()
  if (!Array.isArray(c)) fail(`getMapConflicts() should return an array, got ${short(c)}`)
  return c
}

/**
 * Two (or more) concurrent edits made on replicas of a shared base state.
 * Returns the base update, the individual updates, and their merge.
 */
export const concurrent = (setup, ...ops) => {
  const d0 = new Y.Doc()
  const m0 = d0.get('m')
  if (setup) d0.transact(() => setup(m0, d0))
  const base = full(d0)
  const updates = ops.map(op => {
    const d = new Y.Doc()
    Y.applyUpdate(d, base)
    const before = sv(d)
    d.transact(() => op(d.get('m'), d))
    return Y.encodeStateAsUpdate(d, before)
  })
  return { base, updates, merged: updates.length > 1 ? Y.mergeUpdates(updates) : updates[0] }
}

export const replica = (policy, base) => {
  const d = mkDoc(policy)
  Y.applyUpdate(d, base)
  return d
}

export const isMapConflictError = e =>
  e instanceof Error && (e.name === 'MapConflictError' || e.constructor?.name === 'MapConflictError' ||
    (typeof Y.MapConflictError === 'function' && e instanceof Y.MapConflictError))

/** run f, return thrown error or null */
export const thrown = f => { try { f() } catch (e) { return e } return null }

export const isAmbiguous = c => c.type === 'ambiguous' || c.ambiguous === true
export const hasKey = (cs, k) => cs.some(c => c.key === k)
