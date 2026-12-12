import { equalSplit, origHash, run, shardAll, sh, sorted } from './lib'
const files = ['test/a.test.ts', 'test/b.test.ts', 'test/c.test.ts', 'test/d.test.ts', 'test/e.test.ts']
run(async () => {
  // a=10 (single), b=7 (multi, latest wins), c=6 (legacy), d=5 (single), e absent -> 0
  const history = {
    'test/a.test.ts': { duration: 10, recordedAt: 1700000000 },
    'test/b.test.ts': { observations: [{ duration: 999, recordedAt: 100 }, { duration: 7, recordedAt: 200 }] },
    'test/c.test.ts': 6,
    'test/d.test.ts': { duration: 5, recordedAt: 1700000000 },
  }
  const exp = [['test/a.test.ts', 'test/d.test.ts'], ['test/b.test.ts', 'test/c.test.ts', 'test/e.test.ts']]
  const r = await shardAll({ files, count: 2, seq: { shardStrategy: 'time' }, history })
  const out: string[] = []
  if (JSON.stringify(r.shards) !== JSON.stringify(sorted(exp))) {
    out.push(`shardStrategy 'time', count 2, history mixing single {duration,recordedAt}, multi {observations} (latest), legacy number, and one file absent (duration 0): expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  // custom history path (relative to project root), single-run format
  const r2 = await shardAll({ files, count: 2, seq: { shardStrategy: 'time', durationHistoryPath: 'cfg/h.json' }, history, historyPath: 'cfg/h.json' })
  if (JSON.stringify(r2.shards) !== JSON.stringify(sorted(exp))) {
    out.push(`durationHistoryPath 'cfg/h.json' (relative to root) was not used: expected ${sh(exp)}; observed ${sh(r2.shards)}`)
  }
  // null history (missing/corrupt) -> durationFallbackStrategy
  const ff = ['a', 'b', 'c', 'd', 'e', 'f', 'g'].map(n => `test/${n}.test.ts`)
  for (const count of [2, 3]) {
    const h = origHash(ff, count)
    for (const st of ['time', 'round-robin']) {
      for (const [lbl, hist] of [['no history file', undefined], ['corrupt history file', '{not json']] as const) {
        const a = (await shardAll({ files: ff, count, seq: { shardStrategy: st }, history: hist })).shards
        if (JSON.stringify(a) !== JSON.stringify(h)) {
          out.push(`strategy '${st}', ${lbl}, fallback 'hash' (default), count ${count}: expected existing hash sharding ${sh(h)}; observed ${sh(a)}`)
        }
        const b = (await shardAll({ files: ff, count, seq: { shardStrategy: st, durationFallbackStrategy: 'equal-split' }, history: hist })).shards
        const e = equalSplit(ff, count)
        if (JSON.stringify(b) !== JSON.stringify(e)) {
          out.push(`strategy '${st}', ${lbl}, fallback 'equal-split', count ${count}: expected ${sh(e)}; observed ${sh(b)}`)
        }
      }
    }
  }
  return out
})
