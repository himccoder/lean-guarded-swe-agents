import { check, load, withStack, mk, run, J, ann } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const stack = 'Error: boom\n    at a (/x/a.js:1:1)';
  const msg = 'contact bob@example.com now';
  const ser = (o, e, props = ['stack', 'stackFrames']) => mk(SuperJSON, o, ...props).serialize(e);
  for (const [mode, tag] of [['string', 'Error/stack'], ['frames', 'Error/frames']]) {
    const o = { mode, classFilter: ['TypeError'], sanitizeMessage: true };
    let r = ser(o, withStack(msg, stack));
    check(ann(r) === 'Error' && r.json.message === msg, `errorStack ${J(o)}: a plain Error is not in classFilter ['TypeError']: expected annotation 'Error' and message unchanged ${J(msg)}, observed annotation ${J(r.meta)} message ${J(r.json.message)}`);
    r = ser(o, withStack(msg, stack, TypeError));
    check(ann(r) === tag && r.json.message === 'contact [redacted] now', `errorStack ${J(o)}: a TypeError matches classFilter: expected annotation '${tag}' and message 'contact [redacted] now', observed annotation ${J(r.meta)} message ${J(r.json.message)}`);
    for (const cf of [undefined, []]) {
      const o2 = { mode, sanitizeMessage: true, ...(cf ? { classFilter: cf } : {}) };
      for (const C of [Error, TypeError]) {
        r = ser(o2, withStack(msg, stack, C));
        check(ann(r) === tag && r.json.message === 'contact [redacted] now', `errorStack ${J(o2)}: omitted/empty classFilter means all errors; ${C.name} expected annotation '${tag}' and sanitized message, observed ${J(r.meta)} message ${J(r.json.message)}`);
      }
    }
  }
  // sanitizeMessage default false; patterns
  let r = ser({ mode: 'string' }, withStack(msg, stack));
  check(r.json.message === msg, `sanitizeMessage defaults to false: expected message ${J(msg)}, observed ${J(r.json.message)}`);
  const cases = [['fetch http://example.com/a failed', 'fetch [redacted] failed'], ['fetch https://example.com/a/b failed', 'fetch [redacted] failed'], ['hello bob@example.com done', 'hello [redacted] done'], ['host 192.168.1.10 down', 'host [redacted] down'], ['at https://a.example.org/x mail c.d@e.org from 10.0.0.1 end', 'at [redacted] mail [redacted] from [redacted] end'], ['nothing sensitive here 42', 'nothing sensitive here 42']];
  for (const [m, w] of cases) {
    r = ser({ mode: 'string', sanitizeMessage: true }, withStack(m, stack));
    check(r.json.message === w, `sanitizeMessage:true replaces http/https URLs, emails, IPv4 addresses with [redacted]: input ${J(m)} expected ${J(w)}, observed ${J(r.json.message)}`);
  }
  process.exit(0);
});
