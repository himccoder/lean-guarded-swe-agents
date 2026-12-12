import { run, shardAll, sh, sorted } from './lib'
const t = (n: string) => `test/${n}.test.ts`
run(async () => {
  const out: string[] = []
  // count 2: LPT with shard-load tie -> lowest index. durations 10,6,4,3
  let hist: any = { [t('a')]: 10, [t('b')]: 6, [t('c')]: 4, [t('d')]: 3 }
  let exp = [[t('a'), t('d')], [t('b'), t('c')]]
  let r = await shardAll({ files: ['d', 'c', 'b', 'a'].map(t), count: 2, seq: { shardStrategy: 'time' }, history: hist })
  if (JSON.stringify(r.shards) !== JSON.stringify(sorted(exp))) {
    out.push(`time/LPT count 2, durations a=10 b=6 c=4 d=3 (loads tie 10/10 before d -> lowest shard): expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  // count 3
  hist = { [t('a')]: 9, [t('b')]: 8, [t('c')]: 7, [t('d')]: 6, [t('e')]: 5, [t('f')]: 4 }
  exp = [[t('a'), t('f')], [t('b'), t('e')], [t('c'), t('d')]]
  r = await shardAll({ files: 'fabcde'.split('').map(t), count: 3, seq: { shardStrategy: 'time' }, history: hist })
  if (JSON.stringify(r.shards) !== JSON.stringify(sorted(exp))) {
    out.push(`time/LPT count 3, durations a=9 b=8 c=7 d=6 e=5 f=4: expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  // balanceShardsByTime:true with strategy unset behaves like 'time'
  r = await shardAll({ files: 'fabcde'.split('').map(t), count: 3, seq: { balanceShardsByTime: true }, history: hist })
  if (JSON.stringify(r.shards) !== JSON.stringify(sorted(exp))) {
    out.push(`balanceShardsByTime=true (strategy unset) must shard like 'time': expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  return out
})
