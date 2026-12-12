import { run, sortAll } from './lib'
const t = (n: string) => `test/${n}.test.ts`
run(async () => {
  const out: string[] = []
  // 1) durationBasedSorting: desc by duration, absent last
  let hist: any = { [t('a')]: 30, [t('b')]: 50, [t('c')]: 10 }
  let r = await sortAll({ files: ['a', 'b', 'c', 'd'].map(t), seq: { durationBasedSorting: true }, history: hist })
  if (JSON.stringify(r) !== JSON.stringify(['b', 'a', 'c', 'd'].map(t))) {
    out.push(`durationBasedSorting=true, history a=30 b=50 c=10, d absent: expected sort order [b,a,c,d]; observed [${r.map(x => x.slice(5, 6))}]`)
  }
  // 2) option off (default): history is ignored by sort
  r = await sortAll({ files: ['b', 'a', 'c'].map(t), seq: {}, history: hist })
  if (JSON.stringify(r) !== JSON.stringify(['b', 'a', 'c'].map(t))) {
    out.push(`durationBasedSorting default (false): sort must keep the existing behavior (input order [b,a,c] when no cache info); observed [${r.map(x => x.slice(5, 6))}]`)
  }
  // 3) smoothing table: file t, markers just below/above the expected value (descending order expected: hi, t, lo)
  const obs = (ds: number[]) => ({ observations: ds.map((d, i) => ({ duration: d, recordedAt: 1000 + i })) })
  const cases: Array<[string, any, number]> = [
    ['latest', { observations: [{ duration: 500, recordedAt: 2000 }, { duration: 100, recordedAt: 3000 }, { duration: 900, recordedAt: 1000 }] }, 100],
    ['average', obs([1000, 1001]), 1001],
    ['average', obs([10, 20, 31]), 20],
    ['p95', obs(Array.from({ length: 21 }, (_, i) => 21 - i)), 20],
    ['median', obs([5, 1, 9, 3, 7]), 5],
    ['median', obs([40, 10, 31, 20]), 25],
  ]
  for (const [sm, entry, v] of cases) {
    const h: any = { [t('t')]: entry, [t('lo')]: v - 1, [t('hi')]: v + 1 }
    const o = await sortAll({ files: [t('lo'), t('t'), t('hi')], seq: { durationBasedSorting: true, durationSmoothing: sm as any }, history: h })
    if (JSON.stringify(o) !== JSON.stringify([t('hi'), t('t'), t('lo')])) {
      out.push(`durationSmoothing='${sm}': file with observations ${JSON.stringify(entry.observations.map((x: any) => x.duration))} should smooth to ${v} (between ${v - 1} and ${v + 1}; a tie with a marker also fails); observed order [${o.map(x => x.slice(5, -8))}] instead of [hi,t,lo]`)
    }
  }
  // 4) TTL: expired observations dropped, recordedAt 0 never expires
  const now = Date.now()
  const old = now - 1_000_000
  const h: any = {
    [t('a')]: { duration: 99999, recordedAt: old },
    [t('b')]: { duration: 500, recordedAt: now },
    [t('c')]: 300,
    [t('d')]: { observations: [{ duration: 400, recordedAt: now }, { duration: 9999, recordedAt: old }] },
  }
  const o = await sortAll({ files: ['a', 'b', 'c', 'd', 'e'].map(t), seq: { durationBasedSorting: true, durationHistoryTTL: 60000, durationSmoothing: 'average' }, history: h })
  const head = o.slice(0, 3).map(x => x.slice(5, 6)).join('')
  const tail = o.slice(3).map(x => x.slice(5, 6)).sort().join('')
  if (head !== 'bdc' || tail !== 'ae') {
    out.push(`durationHistoryTTL=60000, average smoothing: a expired (99999), b fresh 500, c legacy 300 (never expires), d = fresh 400 + expired 9999: expected order b,d,c then a/e (no usable history); observed [${o.map(x => x.slice(5, 6))}]`)
  }
  return out
})
