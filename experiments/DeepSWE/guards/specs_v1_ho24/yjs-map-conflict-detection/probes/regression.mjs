// Runs the repo's existing test modules one by one; writes passing test IDs to argv[2].
process.argv.push('--repetition-time', '50')
process.env.NODE_ENV = 'development'
import * as fs from 'node:fs'
const out = process.argv[2]
const testing = await import('/app/node_modules/lib0/src/testing.js').catch(() => import('lib0/testing'))
const mods = ['doc', 'y-map', 'y-array', 'y-text', 'y-xml', 'encoding', 'undo-redo', 'compatibility', 'snapshot', 'updates', 'relativePositions', 'IdSet', 'IdMap', 'attribution', 'delta']
const passed = []
const origWrite = process.stdout.write.bind(process.stdout)
const origLog = console.log
console.log = () => {}
let n = 0
for (const m of mods) {
  let mod
  try { mod = await import(`/app/tests/${m}.tests.js`) } catch (e) { origLog('cannot import ' + m + ': ' + e.message); continue }
  for (const fname of Object.keys(mod)) {
    if (!fname.startsWith('test') || typeof mod[fname] !== 'function') continue
    let ok = false
    try { ok = await testing.run(m, fname, mod[fname], n++, 1000) } catch (e) { ok = false }
    if (ok) passed.push(`${m}::${fname}`)
  }
}
console.log = origLog
fs.writeFileSync(out, passed.join('\n') + '\n')
console.log(`passed ${passed.length}`)
process.exit(0)
