import { run, shardAll, sh, sorted } from './lib'
const t = (n: string) => `test/${n}.test.ts`
run(async () => {
  const out: string[] = []
  // order: a70 b60 c50 d50(path ASC tie-break) e40 f30 g20
  const hist: any = { [t('a')]: 70, [t('b')]: 60, [t('d')]: 50, [t('c')]: 50, [t('e')]: 40, [t('f')]: 30, [t('g')]: 20 }
  const files = 'gfedcba'.split('').map(t)
  // count 3: pointer 0,1,2,2,1,0,0
  let exp = [[t('a'), t('f'), t('g')], [t('b'), t('e')], [t('c'), t('d')]]
  let r = await shardAll({ files, count: 3, seq: { shardStrategy: 'round-robin' }, history: hist })
  if (JSON.stringify(r.shards) !== JSON.stringify(sorted(exp))) {
    out.push(`round-robin count 3 (bouncing pointer 0,1,2,2,1,0,0 over files sorted by duration desc, path asc on ties): expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  // count 2: pointer 0,1,1,0,0,1,1
  exp = [[t('a'), t('d'), t('e')], [t('b'), t('c'), t('f'), t('g')]]
  r = await shardAll({ files, count: 2, seq: { shardStrategy: 'round-robin' }, history: hist })
  if (JSON.stringify(r.shards) !== JSON.stringify(sorted(exp))) {
    out.push(`round-robin count 2 (pointer 0,1,1,0,0,1,1): expected ${sh(exp)}; observed ${sh(r.shards)}`)
  }
  return out
})
