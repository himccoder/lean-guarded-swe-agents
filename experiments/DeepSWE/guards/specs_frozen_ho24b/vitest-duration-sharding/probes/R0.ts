import { J, Violation, mkRoot, run, shardAll, sh, sorted, resolveSeq, init } from './lib'
run(async () => {
  try { await init() } catch (e: any) {
    throw new Violation(`cannot load the node sources (resolveConfig/BaseSequencer/serializeConfig): ${String(e?.message).slice(0, 200)}`)
  }
  let s: any
  try { s = (await resolveSeq({ shardStrategy: 'time', durationHistoryPath: 'h.json' }, mkRoot())).sequence } catch (e: any) {
    throw new Violation(`resolving config with sequence {shardStrategy:'time', durationHistoryPath:'h.json'} failed: ${String(e?.message).slice(0, 200)}`)
  }
  if (s.shardStrategy !== 'time' || s.durationHistoryPath !== 'h.json' || s.durationHistoryMaxRuns !== 1) {
    throw new Violation(`config sequence.shardStrategy/durationHistoryPath/durationHistoryMaxRuns not resolved: got ${J({ a: s.shardStrategy, b: s.durationHistoryPath, c: s.durationHistoryMaxRuns })}`)
  }
  const t = (n: string) => `test/${n}.test.ts`
  const hist: any = { [t('a')]: 10, [t('b')]: 7, [t('c')]: 6, [t('d')]: 5 }
  let r: any
  try { r = await shardAll({ files: ['d', 'c', 'b', 'a'].map(t), count: 2, seq: { shardStrategy: 'time', durationHistoryPath: 'h.json' }, history: hist, historyPath: 'h.json' }) } catch (e: any) {
    throw new Violation(`BaseSequencer.shard with shardStrategy 'time' and a history file failed: ${String(e?.message).slice(0, 200)}`)
  }
  const exp = [[t('a'), t('d')], [t('b'), t('c')]]
  if (J(r.shards) !== J(sorted(exp))) {
    throw new Violation(`shardStrategy 'time' (LPT), history a=10 b=7 c=6 d=5, count 2: expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  return []
})
