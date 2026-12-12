import { check, load, withStack, rt, mk, run, J } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const stack = 'Error: x\n    at a (/x/a.js:1:1)';
  // circular cause chains terminate cleanly
  for (const inc of ['direct', 'deep']) {
    const a = withStack('a', stack), b = withStack('b', stack);
    a.cause = b; b.cause = a;
    const sj = mk(SuperJSON, { mode: 'string', includeCauses: inc }, 'stack');
    let out;
    try { out = rt(sj, a); } catch (e) { check(false, `includeCauses:'${inc}' with a.cause=b, b.cause=a: expected serialization to stop cleanly, observed exception ${String(e && e.message || e).slice(0, 150)}`); }
    check(out instanceof Error && out.message === 'a', `includeCauses:'${inc}' circular cause: expected a restored Error 'a', observed ${J(out && out.message)}`);
  }
  // self-cause
  const s = withStack('s', stack); s.cause = s;
  try { rt(mk(SuperJSON, { mode: 'string', includeCauses: 'deep' }, 'stack'), s); } catch (e) { check(false, `includeCauses:'deep' with e.cause = e: expected clean stop, observed exception ${String(e && e.message || e).slice(0, 150)}`); }
  // AggregateError .errors serialized as-is and restored
  for (const inc of [undefined, 'direct', 'deep']) {
    const ag = new AggregateError([withStack('ea', stack), withStack('eb', stack)], 'agg');
    ag.stack = stack;
    const sj = mk(SuperJSON, { mode: 'string', ...(inc ? { includeCauses: inc } : {}) }, 'stack');
    const out = rt(sj, ag);
    check(out instanceof Error && Array.isArray(out.errors) && out.errors.length === 2 && out.errors[0] instanceof Error && out.errors[0].message === 'ea' && out.errors[1].message === 'eb', `AggregateError (includeCauses ${J(inc)}): expected .errors restored as an array of 2 Errors with messages ea, eb, observed ${J(out && out.errors && out.errors.map(e => e && e.message))}`);
  }
  process.exit(0);
});
