import { run, shardAll, sh, sorted } from './lib'
run(async () => {
  const out: string[] = []
  const files = ['test/pin/x1.ts', 'test/far/y.ts', 'test/u1.ts', 'test/u2.ts', 'test/u3.ts', 'test/u4.ts']
  const hist: any = { 'test/pin/x1.ts': 10, 'test/far/y.ts': 4, 'test/u1.ts': 9, 'test/u2.ts': 8, 'test/u3.ts': 7, 'test/u4.ts': 3 }
  const rules = [{ pattern: '**/pin/**', shardIndex: 1 }, { pattern: '**/pin/x*', shardIndex: 2 }, { pattern: '**/far/**', shardIndex: 99 }]
  // loads start [0,10,4]; u1->s0, u2->s2, u3->s0, u4->s1
  const exp = [['test/u1.ts', 'test/u3.ts'], ['test/pin/x1.ts', 'test/u4.ts'], ['test/far/y.ts', 'test/u2.ts']]
  let r = await shardAll({ files, count: 3, seq: { shardStrategy: 'affinity', shardAffinityRules: rules }, history: hist })
  const out0 = JSON.stringify(r.shards) !== JSON.stringify(sorted(exp))
  if (out0) {
    out.push(`affinity count 3, rules [**/pin/** -> 1, **/pin/x* -> 2, **/far/** -> 99 (clamped to 2)], unmatched files by LPT counting affinity loads: expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  // no rule matches any file -> same as 'time'
  const files2 = 'fabcde'.split('').map(n => `test/${n}.test.ts`)
  const hist2: any = Object.fromEntries('abcdef'.split('').map((n, i) => [`test/${n}.test.ts`, 9 - i]))
  const exp2 = [['test/a.test.ts', 'test/f.test.ts'], ['test/b.test.ts', 'test/e.test.ts'], ['test/c.test.ts', 'test/d.test.ts']]
  for (const rl of [[{ pattern: '**/nomatch/**', shardIndex: 0 }], []]) {
    r = await shardAll({ files: files2, count: 3, seq: { shardStrategy: 'affinity', shardAffinityRules: rl }, history: hist2 })
    if (JSON.stringify(r.shards) !== JSON.stringify(sorted(exp2))) {
      out.push(`affinity with rules ${JSON.stringify(rl)} matching no file must fall back to 'time': expected ${sh(exp2)}; observed ${sh(r.shards)}`)
    }
  }
  return out
})
