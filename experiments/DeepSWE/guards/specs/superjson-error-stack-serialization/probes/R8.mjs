import { check, load, withStack, rt, mk, run, J } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const stack = 'Error: x\n    at a (/x/a.js:1:1)';
  const chain = () => { const e2 = withStack('e2', stack); const e1 = withStack('e1 bob@example.com', stack, Error, { cause: e2 }); return withStack('e0', stack, Error, { cause: e1 }); };
  const go = (o, e = chain()) => rt(mk(SuperJSON, { mode: 'string', ...o }, 'stack'), e);
  let o = go({});
  check(o instanceof Error && o.message === 'e0' && o.cause === undefined, `errorStack {mode:'string'} (includeCauses defaults to none): expected Error 'e0' without cause, observed cause=${J(o.cause && o.cause.message)}`);
  o = go({ includeCauses: 'none' });
  check(o.cause === undefined, `includeCauses:'none': expected no cause, observed ${J(o.cause && o.cause.message)}`);
  o = go({ includeCauses: 'direct' });
  check(o.cause instanceof Error && o.cause.message === 'e1 bob@example.com' && o.cause.cause === undefined, `includeCauses:'direct': expected immediate cause 'e1 ...' kept and its own cause dropped, observed cause=${J(o.cause && o.cause.message)} cause.cause=${J(o.cause && o.cause.cause && o.cause.cause.message)}`);
  for (const extra of [{}, { maxCauseDepth: 16 }]) {
    o = go({ includeCauses: 'deep', ...extra });
    check(o.cause instanceof Error && o.cause.cause instanceof Error && o.cause.cause.message === 'e2', `includeCauses:'deep' ${J(extra)}: expected the whole 3-error chain e0 -> e1 -> e2 restored, observed ${J(o.cause && o.cause.message)} -> ${J(o.cause && o.cause.cause && o.cause.cause.message)}`);
  }
  for (const bad of ['x', 1.5]) {
    o = go({ includeCauses: 'deep', maxCauseDepth: bad });
    check(o.cause === undefined, `includeCauses:'deep' with non-integer maxCauseDepth ${J(bad)}: expected fallback to includeCauses=none (no cause), observed cause=${J(o.cause && o.cause.message)}`);
  }
  for (const nonErr of ['just a string', { a: 1 }, 42]) {
    o = go({ includeCauses: 'direct' }, withStack('top', stack, Error, { cause: nonErr }));
    check(o.cause === undefined, `includeCauses:'direct' with non-Error cause ${J(nonErr)}: expected it dropped, observed ${J(o.cause)}`);
  }
  // sanitization applies to kept causes too
  o = go({ includeCauses: 'deep', sanitizeMessage: true });
  check(o.cause && o.cause.message === 'e1 [redacted]', `sanitizeMessage:true with includeCauses:'deep': expected the kept cause message 'e1 [redacted]', observed ${J(o.cause && o.cause.message)}`);
  process.exit(0);
});
