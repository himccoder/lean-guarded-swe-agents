/* Generic guard harness: loads the rule, runs the check module named by GUARD_CHECK, writes $GUARD_TMP/result.json. */
const fs = require('fs');

test('guard harness', () => {
  const out = process.env.GUARD_TMP + '/result.json';
  const write = (r: any) => fs.writeFileSync(out, JSON.stringify(r));
  let mod: any;
  try {
    mod = require('../src/rules/auto-toc');
  } catch (e: any) {
    write({status: 'import', msgs: ['could not import default export from src/rules/auto-toc.ts: ' + String((e && e.message) || e).split('\n').slice(0, 2).join(' | ')]});
    return;
  }
  const AutoToc = mod && mod.default;
  if (typeof AutoToc !== 'function' || typeof AutoToc.getRule !== 'function') {
    write({status: 'import', msgs: ['src/rules/auto-toc.ts has no default export that is a rule class (AutoToc.getRule is missing)']});
    return;
  }
  class Skip extends Error {}
  try {
    const rule = AutoToc.getRule();
    const ctx = {
      AutoToc, rule,
      src: (p: string) => require('../src/' + p),
      apply: (text: string, opts?: any) => rule.apply(text, opts === undefined ? {} : opts),
      skip: (m: string) => { throw new Skip(m); },
    };
    const msgs = require(process.env.GUARD_CHECK)(ctx);
    write({status: msgs.length ? 'fail' : 'ok', msgs});
  } catch (e: any) {
    if (e instanceof Skip) write({status: 'skip', msgs: [e.message]});
    else write({status: 'fail', msgs: ['the rule threw while processing a pinned input: ' + String((e && e.message) || e).split('\n').slice(0, 2).join(' | ')]});
  }
});
