import { run, shardAll, sh } from './lib'
const t = (n: string) => `test/${n}.test.ts`
run(async () => {
  const out: string[] = []
  const hist: any = { [t('s1')]: 100, [t('s2')]: 90, [t('s3')]: 80, [t('s4')]: 70, [t('r1')]: 10, [t('r2')]: 5, [t('r3')]: 3 }
  const files = Object.keys(hist)
  const all = [...files].sort()
  const cover = (r: string[][]) => JSON.stringify(r.flat().sort()) === JSON.stringify(all)
  let slowSet = ['s1', 's2', 's3', 's4']
  const isSlow = (f: string) => slowSet.some(x => f.includes(`/${x}.`))
  // threshold 50 -> 4 slow, count 3 (slow >= count)
  let r = await shardAll({ files, count: 3, seq: { shardStrategy: 'time', isolateSlowThreshold: 50 }, history: hist })
  let ok = cover(r.shards) && r.shards[0].length === 1 && isSlow(r.shards[0][0]) && r.shards[1].length === 1 && isSlow(r.shards[1][0])
    && r.shards[2].length === 5 && r.shards[2].filter(isSlow).length === 2
  if (!ok) {
    out.push(`isolateSlowThreshold=50, count 3, slow files s1..s4 (>50): expected shards 1 and 2 hold exactly one slow file each, shard 3 holds the 2 extra slow files plus all 3 remaining; observed ${sh(r.shards)}`)
  }
  // threshold 75 -> 3 slow == count
  slowSet = ['s1', 's2', 's3']
  r = await shardAll({ files, count: 3, seq: { shardStrategy: 'time', isolateSlowThreshold: 75 }, history: hist })
  ok = cover(r.shards) && [0, 1].every(i => r.shards[i].length === 1 && isSlow(r.shards[i][0])) && r.shards[2].length === 5 && r.shards[2].filter(isSlow).length === 1
  if (!ok) {
    out.push(`isolateSlowThreshold=75, count 3, slow s1..s3: expected shards 1,2 one slow file each, shard 3 one slow file plus all remaining (s4,r1,r2,r3); observed ${sh(r.shards)}`)
  }
  // threshold 85 -> 2 slow < count 3: each slow file in a different shard, every file assigned once
  r = await shardAll({ files, count: 3, seq: { shardStrategy: 'time', isolateSlowThreshold: 85 }, history: hist })
  const slowShards = r.shards.map(s => s.filter(f => f.includes('s1') || f.includes('s2')).length)
  ok = cover(r.shards) && slowShards.every(n => n <= 1) && slowShards.reduce((a, b) => a + b, 0) === 2
  if (!ok) {
    out.push(`isolateSlowThreshold=85, count 3, slow s1,s2: expected the two slow files in different shards and every file in exactly one shard; observed ${sh(r.shards)}`)
  }
  return out
})
