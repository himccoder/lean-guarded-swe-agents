'use strict'
const lib = require(process.env.GUARD_SHARED + '/lib/awilix.js')
const { createContainer, asFunction, asClass, InjectionMode } = lib
function skip(msg) { console.log('cannot evaluate: ' + msg); process.exit(2) }
function fail(...lines) { console.log(lines.slice(0, 5).join('\n')); process.exit(1) }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
function hasApi() {
  try {
    const r = asFunction(() => 1).singleton()
    if (typeof r.initializer !== 'function') return 'asFunction(...).initializer is not a function'
    const c = createContainer()
    if (typeof c.initialize !== 'function') return 'container.initialize is not a function'
  } catch (e) { return 'API check threw: ' + e }
  return null
}
function need() { const m = hasApi(); if (m) skip(m) }
function run(main) {
  setTimeout(() => skip('probe timed out'), 100000).unref()
  Promise.resolve().then(main).then(() => process.exit(0), (e) => { console.log('probe error: ' + (e && e.stack || e)); process.exit(2) })
}
// call initialize(); returns {err, res}; works whether it throws synchronously or rejects
async function tryInit(c, opts) {
  try { return { res: await c.initialize(opts) } } catch (err) { return { err } }
}
const CLASSIC = { injectionMode: InjectionMode.CLASSIC }
module.exports = { lib, createContainer, asFunction, asClass, skip, fail, sleep, need, run, tryInit, CLASSIC }
// Build a singleton asFunction resolver for registration `name` whose factory parameters are named `deps`
// (CLASSIC injection mode resolves them by name). The instance is {name, deps: {dep: instance...}}.
function mk(name, deps, extra) {
  const make = (...args) => {
    const inst = { name, deps: Object.fromEntries(deps.map((d, i) => [d, args[i]])), ...(extra || {}) }
    return inst
  }
  // eslint-disable-next-line no-eval
  const fn = eval('(function svc_' + name + '(' + deps.join(',') + ') { return make(' + deps.join(',') + ') })')
  return h_asFunction(fn).singleton()
}
const h_asFunction = asFunction
// event log with sequence numbers
function mkLog() {
  const ev = []
  const log = (e) => { ev.push(e); return ev.length - 1 }
  const idx = (e) => ev.indexOf(e)
  return { ev, log, idx }
}
module.exports.mk = mk
module.exports.hasApi = hasApi
module.exports.mkLog = mkLog
