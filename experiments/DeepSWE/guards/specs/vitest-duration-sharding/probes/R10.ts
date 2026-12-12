import { run, shardAll } from './lib'
const t = (n: string) => `test/${n}.test.ts`
run(async () => {
  const out: string[] = []
  const cases: Array<[number, number, number, string[] | null]> = [
    // [durA, durB, threshold, expected tokens or null for no warning]
    [9, 3, 0.5, ['ratio=0.33', 'threshold=0.50']],
    [9, 7, 0.8, ['ratio=0.78', 'threshold=0.80']],
    [9, 3, 1, ['ratio=0.33', 'threshold=1.00']],
    [9, 3, 0.3, null],
    [5, 5, 1, null],
    [9, 3, 0, null],
  ]
  for (const [da, db, thr, tokens] of cases) {
    const r = await shardAll({ files: [t('a'), t('b')], count: 2, seq: { shardStrategy: 'time', rebalanceThreshold: thr }, history: { [t('a')]: da, [t('b')]: db } })
    const w = r.warns
    if (tokens === null) {
      if (w.some(x => x.includes('ratio='))) {
        out.push(`rebalanceThreshold=${thr}, loads ${da}/${db}: no warning expected (ratio >= threshold or threshold 0); logger.warn got: ${w[0].slice(0, 120)}`)
      }
    }
    else if (!w.some(x => tokens.every(k => x.includes(k)))) {
      out.push(`rebalanceThreshold=${thr}, shard loads ${da}/${db}: expected ctx.logger.warn message containing '${tokens.join("' and '")}'; observed warnings: ${JSON.stringify(w).slice(0, 150)}`)
    }
  }
  return out
})
