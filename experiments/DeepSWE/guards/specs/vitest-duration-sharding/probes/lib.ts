import { mkdirSync, mkdtempSync, realpathSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'

let M: any

export async function init() {
  if (M) {
    return M
  }
  ;(globalThis as any).__VITEST_GENERATE_UI_TOKEN__ = true
  const vite: any = await import('vite')
  const { resolveConfig } = await import('/app/packages/vitest/src/node/config/resolveConfig' as any)
  const { BaseSequencer } = await import('/app/packages/vitest/src/node/sequencers/BaseSequencer' as any)
  const { TestSpecification } = await import('/app/packages/vitest/src/node/test-specification' as any)
  const { serializeConfig } = await import('/app/packages/vitest/src/node/config/serializeConfig' as any)
  M = { vite, resolveConfig, BaseSequencer, TestSpecification, serializeConfig }
  return M
}

const noop: any = new Proxy(() => noop, { get: (_t, p) => (p === Symbol.toPrimitive ? () => '' : noop), apply: () => undefined })

export function mkRoot(): string {
  const base = process.env.GUARD_TMP || tmpdir()
  mkdirSync(base, { recursive: true })
  return realpathSync(mkdtempSync(join(base, 'proj-')))
}

export function writeHistory(root: string, content: any, path = 'duration-history.json') {
  const full = join(root, path)
  mkdirSync(dirname(full), { recursive: true })
  writeFileSync(full, typeof content === 'string' ? content : JSON.stringify(content))
}

/** resolve a config like vitest does at startup; throws if the config is rejected */
export async function resolveSeq(seq: any, root: string, shard = '1/2'): Promise<any> {
  const m = await init()
  const viteConfig = await m.vite.resolveConfig({ configFile: false, root, logLevel: 'silent' }, 'serve')
  const vitest: any = { logger: noop, mode: 'test', _cliOptions: {}, vite: { config: viteConfig } }
  return m.resolveConfig(vitest, { root, shard, sequence: seq }, viteConfig)
}

function makeCtx(resolved: any, root: string, index: number, count: number, warns: string[]) {
  const logger = new Proxy({}, {
    get: (_t, p) => {
      if (p === 'warn') {
        return (...a: any[]) => { warns.push(a.map(String).join(' ')) }
      }
      return noop
    },
  })
  return {
    config: { ...resolved, root, shard: { index, count } },
    logger,
    cache: { getFileTestResults: () => undefined, getFileStats: () => undefined },
  } as any
}

function specs(m: any, root: string, files: string[]) {
  const project: any = { name: 'test', config: { root, sequence: { groupOrder: 0 } } }
  return files.map(f => new m.TestSpecification(project, join(root, f), 'forks'))
}

const rel = (root: string, s: any) => String(s.moduleId).slice(root.length + 1)

/**
 * Shards `files` (relative paths) over `count` shards through BaseSequencer.shard.
 * history: object (written as JSON), string (raw content) or undefined (no file).
 * Returns per-shard sorted relative paths, and warnings logged during shard 1.
 */
export async function shardAll(o: { files: string[], count: number, seq: any, history?: any, historyPath?: string }) {
  const m = await init()
  const root = mkRoot()
  if (o.history !== undefined) {
    writeHistory(root, o.history, o.historyPath)
  }
  const resolved = await resolveSeq(o.seq, root, `1/${o.count}`)
  const shards: string[][] = []
  let warns: string[] = []
  for (let i = 1; i <= o.count; i++) {
    const w: string[] = []
    const ctx = makeCtx(resolved, root, i, o.count, w)
    const seqr = new m.BaseSequencer(ctx)
    const out = await seqr.shard(specs(m, root, o.files))
    shards.push(out.map((s: any) => rel(root, s)).sort())
    if (i === 1) {
      warns = w
    }
  }
  return { shards, warns }
}

/** BaseSequencer.sort on the given files; returns relative paths in resulting order */
export async function sortAll(o: { files: string[], seq: any, history?: any, historyPath?: string }) {
  const m = await init()
  const root = mkRoot()
  if (o.history !== undefined) {
    writeHistory(root, o.history, o.historyPath)
  }
  const resolved = await resolveSeq(o.seq, root, '1/2')
  const ctx = makeCtx(resolved, root, 1, 2, [])
  delete ctx.config.shard
  const seqr = new m.BaseSequencer(ctx)
  const out = await seqr.sort(specs(m, root, o.files))
  return out.map((s: any) => rel(root, s))
}

export const J = (x: any) => JSON.stringify(x)
export const eq = (a: any, b: any) => J(a) === J(b)
export const sorted = (a: string[][]) => a.map(x => [...x].sort())

/**
 * Run a probe body. The body returns an array of violation strings (empty = pass).
 * Anything thrown is "could not evaluate" (exit 2) unless it is wrapped by `fail()`.
 */
export class Violation extends Error {}
export function run(body: () => Promise<string[]>) {
  body().then((v) => {
    if (v.length) {
      console.log(v.slice(0, 5).join('\n'))
      process.exit(1)
    }
    console.log('ok')
    process.exit(0)
  }, (e) => {
    if (e instanceof Violation) {
      console.log(e.message.split('\n').slice(0, 5).join('\n'))
      process.exit(1)
    }
    console.log(`could not evaluate: ${String(e?.stack || e).split('\n').slice(0, 4).join(' | ')}`)
    process.exit(2)
  })
}

// ---- original hash-based algorithm, recomputed independently (existing behavior) ----
import { createHash } from 'node:crypto'
export function origHash(files: string[], count: number): string[][] {
  const sorted = files
    .map(f => ({ f, h: createHash('sha1').update(`/${f}`).digest('hex') }))
    .sort((a, b) => (a.h < b.h ? -1 : a.h > b.h ? 1 : 0))
  const n = sorted.length
  const base = Math.floor(n / count)
  const rem = n % count
  const out: string[][] = []
  for (let index = 1; index <= count; index++) {
    let start: number
    let end: number
    if (rem >= index) {
      start = (base + 1) * (index - 1)
      end = (base + 1) * index
    }
    else {
      start = rem * (base + 1) + (index - rem - 1) * base
      end = start + base
    }
    out.push(sorted.slice(start, end).map(x => x.f).sort())
  }
  return out
}
export function equalSplit(files: string[], count: number): string[][] {
  const s = [...files].sort()
  const out: string[][] = Array.from({ length: count }, () => [])
  s.forEach((f, i) => out[i % count].push(f))
  return out.map(x => x.sort())
}
/** history object with legacy numeric entries */
export const legacy = (d: Record<string, number>) => d
export function sh(files: string[][]): string { return files.map((s, i) => `shard${i + 1}=[${s.join(',')}]`).join(' ') }
