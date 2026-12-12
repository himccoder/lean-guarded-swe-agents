import { J, mkRoot, resolveSeq, run } from './lib'
run(async () => {
  const root = mkRoot()
  const cases: Array<[any, string, boolean]> = [
    [{ balanceShardsByTime: true }, 'time', true],
    [{ balanceShardsByTime: true, shardStrategy: 'time' }, 'time', true],
    [{ balanceShardsByTime: true, shardStrategy: 'hash' }, 'hash', false],
    [{ balanceShardsByTime: true, shardStrategy: 'round-robin' }, 'round-robin', false],
    [{ balanceShardsByTime: true, shardStrategy: 'affinity' }, 'affinity', false],
    [{ balanceShardsByTime: false }, 'hash', false],
    [{ shardStrategy: 'time' }, 'time', false],
  ]
  const out: string[] = []
  for (const [inp, strat, bal] of cases) {
    const s = (await resolveSeq(inp, root)).sequence
    if (s.shardStrategy !== strat || s.balanceShardsByTime !== bal) {
      out.push(`sequence ${J(inp)}: expected shardStrategy=${strat} balanceShardsByTime=${bal}, resolved ${s.shardStrategy} / ${s.balanceShardsByTime}`)
    }
  }
  return out
})
