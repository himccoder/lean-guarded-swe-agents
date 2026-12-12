import { fail, check, load, withStack, rt, mk, run, J, ann } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  // A: defaults (trim on, newline normalisation off), annotation, other allowed props kept
  let sj = mk(SuperJSON, { mode: 'string' }, 'stack', 'code');
  let e = withStack('boom', 'Error: boom\n    at a (/x/a.js:1:1)\n\t at b (/x/b.js:2:2)'); e.code = 'E7';
  let r = sj.serialize(e);
  check(ann(r) === 'Error/stack', `errorStack {mode:'string'}, stack allowed: expected annotation 'Error/stack', observed ${J(r.meta)}`);
  const want = 'Error: boom\nat a (/x/a.js:1:1)\nat b (/x/b.js:2:2)';
  check(r.json.stack === want, `string mode defaults: expected stack ${J(want)} (leading whitespace of non-header lines trimmed), observed ${J(r.json.stack)}`);
  let o = rt(sj, e);
  check(o instanceof Error && o.stack === want && o.code === 'E7', `string mode round trip: expected Error with stack ${J(want)} and code 'E7', observed stack=${J(o.stack)} code=${J(o.code)}`);
  // B: trim off, newlines normalisation off by default -> stack unchanged
  const raw = 'Error: x\r\n    at a (/x/a.js:1:1)\r\n    at b (/x/b.js:2:2)';
  sj = mk(SuperJSON, { mode: 'string', trimLeadingWhitespace: false }, 'stack');
  r = sj.serialize(withStack('x', raw));
  check(r.json.stack === raw, `{mode:'string', trimLeadingWhitespace:false}: expected stack unchanged ${J(raw)}, observed ${J(r.json.stack)}`);
  // C: normalizeNewlines converts CRLF and CR to LF; trim off keeps indentation
  const raw2 = 'Error: x\r\n    at a (/x/a.js:1:1)\r    at b (/x/b.js:2:2)';
  sj = mk(SuperJSON, { mode: 'string', normalizeNewlines: true, trimLeadingWhitespace: false }, 'stack');
  r = sj.serialize(withStack('x', raw2));
  const w2 = 'Error: x\n    at a (/x/a.js:1:1)\n    at b (/x/b.js:2:2)';
  check(r.json.stack === w2, `{mode:'string', normalizeNewlines:true, trimLeadingWhitespace:false}: expected ${J(w2)}, observed ${J(r.json.stack)}`);
  // D: normalizeNewlines true + trim default
  sj = mk(SuperJSON, { mode: 'string', normalizeNewlines: true }, 'stack');
  r = sj.serialize(withStack('x', 'Error: x\r\n   at a (/x/a.js:1:1)\r at b (/x/b.js:2:2)'));
  const w3 = 'Error: x\nat a (/x/a.js:1:1)\nat b (/x/b.js:2:2)';
  check(r.json.stack === w3, `{mode:'string', normalizeNewlines:true}: expected ${J(w3)}, observed ${J(r.json.stack)}`);
  process.exit(0);
});
