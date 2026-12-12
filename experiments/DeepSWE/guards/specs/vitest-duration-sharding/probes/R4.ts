import { J, init, mkRoot, resolveSeq, run } from './lib'
run(async () => {
  const m = await init()
  const seq: any = { shardStrategy: 'affinity', balanceShardsByTime: false, recordFileDurations: true, durationBasedSorting: true, durationHistoryTTL: 5000, durationHistoryPath: 'h/x.json', durationHistoryMaxRuns: 3, durationSmoothing: 'p95', shardAffinityRules: [{ pattern: '**/a', shardIndex: 1 }], rebalanceThreshold: 0.5, isolateSlowThreshold: 100, durationFallbackStrategy: 'equal-split' }
  const keys = Object.keys(seq)
  const resolved = await resolveSeq({ ...seq }, mkRoot())
  const ser = m.serializeConfig({ config: resolved, globalConfig: resolved, _vite: undefined, isBrowserEnabled: () => false, name: '', vitest: {}, isRootProject: () => true, getRootProject: () => ({}) })
  const out: string[] = []
  for (const k of keys) {
    if (J(ser.sequence?.[k]) !== J(seq[k])) {
      out.push(`serialized worker config sequence.${k}: expected ${J(seq[k])}, got ${J(ser.sequence?.[k])}`)
    }
  }
  return out
})
