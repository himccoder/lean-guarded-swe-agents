import { J, mkRoot, resolveSeq, run } from './lib'
run(async () => {
  const root = mkRoot()
  await resolveSeq({}, root) // sanity: failure here => exit 2
  const invalid: Array<[string, any]> = [
    ['shardStrategy', 'foo'], ['shardStrategy', 5],
    ['balanceShardsByTime', 'yes'], ['recordFileDurations', 'true'], ['durationBasedSorting', 'no'],
    ['durationHistoryTTL', -1], ['durationHistoryTTL', Number.NaN], ['durationHistoryTTL', Infinity], ['durationHistoryTTL', 'abc'],
    ['durationHistoryPath', ''], ['durationHistoryPath', ' a.json'], ['durationHistoryPath', 'a.json '], ['durationHistoryPath', 5],
    ['durationHistoryMaxRuns', 0], ['durationHistoryMaxRuns', 1.5], ['durationHistoryMaxRuns', -2],
    ['durationSmoothing', 'mean'],
    ['shardAffinityRules', 'x'], ['shardAffinityRules', {}],
    ['shardAffinityRules', [{ pattern: 'a', shardIndex: -1 }]], ['shardAffinityRules', [{ pattern: 'a', shardIndex: 1.5 }]],
    ['shardAffinityRules', [{ shardIndex: 0 }]], ['shardAffinityRules', [{ pattern: 5, shardIndex: 0 }]], ['shardAffinityRules', [{ pattern: 'a' }]],
    ['rebalanceThreshold', -0.1], ['rebalanceThreshold', 1.5],
    ['isolateSlowThreshold', -1],
    ['durationFallbackStrategy', 'foo'],
  ]
  const valid: Array<[string, any]> = [
    ['shardStrategy', 'hash'], ['shardStrategy', 'time'], ['shardStrategy', 'round-robin'], ['shardStrategy', 'affinity'],
    ['balanceShardsByTime', true], ['recordFileDurations', true], ['durationBasedSorting', true],
    ['durationHistoryTTL', 0], ['durationHistoryTTL', 1.5], ['durationHistoryTTL', 86400000],
    ['durationHistoryPath', 'a/b.json'],
    ['durationHistoryMaxRuns', 1], ['durationHistoryMaxRuns', 5],
    ['durationSmoothing', 'latest'], ['durationSmoothing', 'average'], ['durationSmoothing', 'p95'], ['durationSmoothing', 'median'],
    ['shardAffinityRules', []], ['shardAffinityRules', [{ pattern: '**/x', shardIndex: 0 }, { pattern: 'y', shardIndex: 7 }]],
    ['rebalanceThreshold', 0], ['rebalanceThreshold', 0.5], ['rebalanceThreshold', 1],
    ['isolateSlowThreshold', 0], ['isolateSlowThreshold', 2.5],
    ['durationFallbackStrategy', 'hash'], ['durationFallbackStrategy', 'equal-split'],
  ]
  const out: string[] = []
  for (const [k, v] of invalid) {
    let threw = false
    try { await resolveSeq({ [k]: v }, root) } catch { threw = true }
    if (!threw) {
      out.push(`sequence.${k}=${v === undefined || Number.isNaN(v) || v === Infinity ? String(v) : J(v)} is invalid but resolving the config did not throw`)
    }
  }
  for (const [k, v] of valid) {
    try { await resolveSeq({ [k]: v }, root) } catch (e: any) {
      out.push(`sequence.${k}=${J(v)} is valid but resolving the config threw: ${String(e?.message).slice(0, 100)}`)
    }
  }
  return out
})
