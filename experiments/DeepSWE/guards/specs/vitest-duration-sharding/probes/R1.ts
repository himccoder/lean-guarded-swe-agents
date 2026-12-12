import { J, mkRoot, resolveSeq, run } from './lib'
run(async () => {
  const s = (await resolveSeq({}, mkRoot())).sequence
  const exp: any = { shardStrategy: 'hash', balanceShardsByTime: false, recordFileDurations: false, durationBasedSorting: false, durationHistoryTTL: 0, durationHistoryPath: 'duration-history.json', durationHistoryMaxRuns: 1, durationSmoothing: 'latest', shardAffinityRules: [], rebalanceThreshold: 0, isolateSlowThreshold: 0, durationFallbackStrategy: 'hash' }
  const bad: string[] = []
  for (const k of Object.keys(exp)) {
    if (J(s[k]) !== J(exp[k])) {
      bad.push(`default of sequence.${k}: expected ${J(exp[k])}, resolved ${J(s[k])}`)
    }
  }
  return bad
})
