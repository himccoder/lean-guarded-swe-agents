import { check, load, withStack, rt, mk, run, J, eq, ann } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const stack = 'Error: boom\n    at a (/x/a.js:1:1)\n    at b (/x/b.js:2:2)';
  const want = [{ raw: 'Error: boom' }, { raw: 'at a (/x/a.js:1:1)' }, { raw: 'at b (/x/b.js:2:2)' }];
  const sj = mk(SuperJSON, { mode: 'frames' }, 'stackFrames');
  const r = sj.serialize(withStack('boom', stack));
  check(ann(r) === 'Error/frames', `errorStack {mode:'frames'}, stackFrames allowed: expected annotation 'Error/frames', observed ${J(r.meta)}`);
  check(eq(r.json.stackFrames, want), `frames mode: expected json.stackFrames ${J(want)} (header is the first {raw} entry; array of {raw:string} only), observed ${J(r.json.stackFrames)}`);
  // not allowed -> not serialized
  const sj0 = mk(SuperJSON, { mode: 'frames' }, 'stack');
  const r0 = sj0.serialize(withStack('boom', stack));
  check(r0.json.stackFrames == null, `frames mode with only 'stack' allowed: stackFrames must not be serialized, observed ${J(r0.json.stackFrames)}`);
  // round trip through containers
  const mkE = () => withStack('boom', stack);
  const v = { m: new Map([['k', mkE()]]), s: new Set([mkE()]), a: [mkE()], o: { n: mkE() }, top: mkE() };
  for (const via of ['stringify', 'serialize']) {
    const out = via === 'stringify' ? rt(sj, v) : sj.deserialize(JSON.parse(JSON.stringify(sj.serialize(v))));
    const got = { m: out.m.get('k'), s: [...out.s][0], a: out.a[0], o: out.o.n, top: out.top };
    for (const [k, e] of Object.entries(got)) {
      check(e instanceof Error && eq(e.stackFrames, want), `frames mode round trip (${via}) of an Error inside container '${k}' (Map value / Set member / array / object / top level): expected Error with stackFrames ${J(want)}, observed ${J(e && e.stackFrames)}`);
    }
  }
  process.exit(0);
});
