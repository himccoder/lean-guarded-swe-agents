import { equalSplit, origHash, run, shardAll, sh } from './lib'
run(async () => {
  const out: string[] = []
  const files = ['test/a.test.ts', 'test/b.test.ts', 'test/c.test.ts', 'test/d.test.ts', 'test/e.test.ts', 'test/f.test.ts', 'test/g.test.ts']
  const hist: any = Object.fromEntries(files.map((f, i) => [f, 100 - i * 7]))
  const chk = (label: string, got: string[][], exp: string[][]) => {
    if (JSON.stringify(got) !== JSON.stringify(exp)) {
      out.push(`${label}: expected ${sh(exp)}; observed ${sh(got)}`)
    }
  }
  for (const count of [2, 3]) {
    const h = origHash(files, count)
    chk(`default config (strategy 'hash', no history), count ${count}, must equal the existing hash-based algorithm`, (await shardAll({ files, count, seq: {} })).shards, h)
    chk(`strategy 'hash' with a history file present, count ${count}: history must not change hash sharding`, (await shardAll({ files, count, seq: { shardStrategy: 'hash' }, history: hist })).shards, h)
  }
  return out
})
