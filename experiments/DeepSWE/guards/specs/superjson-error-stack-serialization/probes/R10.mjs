import { check, load, withStack, rt, mk, run, J } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const stack = 'TypeError: boom\n    at a (/x/y/a.js:1:1)\n    at b (/x/y/b.js:2:2)';
  const sj = mk(SuperJSON, { mode: 'string', sanitizeMessage: true, includeCauses: 'direct', redactPaths: 'basename' }, 'stack');
  if (typeof sj.registerErrorStackProcessor !== 'function') check(false, 'SuperJSON instance has no registerErrorStackProcessor(className, fn)');
  const seen = [];
  sj.registerErrorStackProcessor('TypeError', o => {
    seen.push({ name: o.name, message: o.message, stack: o.stack, hasCause: o.cause != null, causeMsg: o.cause && o.cause.message });
    return { ...o, message: o.message + '!' };
  });
  const seenR = [];
  sj.registerErrorStackProcessor('RangeError', o => { seenR.push(1); return { name: o.name, message: 'replaced', stack: o.stack }; });
  const te = withStack('mail a@b.com', stack, TypeError, { cause: new Error('inner') });
  const out = rt(sj, te);
  check(seen.length >= 1, `registerErrorStackProcessor('TypeError', fn): expected fn called for a TypeError serialization, observed ${seen.length} calls`);
  const s0 = seen[0];
  check(s0.name === 'TypeError' && s0.message === 'mail [redacted]', `hook for TypeError: expected input {name:'TypeError', message:'mail [redacted]'} (sanitization runs before the hook), observed name=${J(s0.name)} message=${J(s0.message)}`);
  const sl = typeof s0.stack === 'string' ? s0.stack.split('\n') : [];
  check(sl.length === 3 && sl[0] === 'TypeError: boom' && sl[1].startsWith('at a') && !s0.stack.includes('/x/y'), `hook for TypeError: expected the already processed stack (trimmed lines, basename-redacted paths) as input, observed ${J(s0.stack)}`);
  check(s0.hasCause && s0.causeMsg === 'inner', `hook for TypeError with includeCauses:'direct': expected input to already include the cause 'inner' (cause inclusion runs before the hook), observed hasCause=${s0.hasCause} causeMsg=${J(s0.causeMsg)}`);
  check(out instanceof Error && out.message === 'mail [redacted]!', `hook return value must replace the serialized error: expected restored message 'mail [redacted]!', observed ${J(out && out.message)}`);
  // other class names are not affected
  const out2 = rt(sj, withStack('plain', stack, Error));
  check(out2.message === 'plain', `hook registered for 'TypeError' must not run for a plain Error: expected message 'plain', observed ${J(out2.message)}`);
  const out3 = rt(sj, withStack('rng', stack, RangeError));
  check(out3.message === 'replaced' && seenR.length >= 1, `hook for 'RangeError' returning {name,message:'replaced',stack}: expected restored message 'replaced', observed ${J(out3.message)}`);
  process.exit(0);
});
