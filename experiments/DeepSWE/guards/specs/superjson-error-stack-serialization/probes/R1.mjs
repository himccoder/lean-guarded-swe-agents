import { fail, check, load, withStack, rt, mk, run, eq, J } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const raw = 'Error: boom\r\n    at a (/x/a.js:1:1)\n\tat b (/x/b.js:2:2)';
  const e = withStack('boom', raw, Error, { cause: new Error('inner') });
  // no errorStack, stack not allowed
  const sj = mk(SuperJSON, undefined);
  const r = sj.serialize(e);
  check(eq(r.meta && r.meta.values, ['Error', { cause: ['Error'] }]), `no errorStack option: expected meta.values ['Error',{cause:['Error']}], observed ${J(r.meta)}`);
  check(r.json.name === 'Error' && r.json.message === 'boom' && r.json.cause && r.json.cause.message === 'inner', `no errorStack option: expected json name/message/cause kept, observed ${J(r.json)}`);
  check(r.json.stack === undefined, `no errorStack option, stack not allowed: expected no stack in json, observed ${J(r.json.stack)}`);
  // no errorStack, allowErrorProps as before
  const sj2 = mk(SuperJSON, undefined, 'stack', 'code');
  const e2 = withStack('boom', raw); e2.code = 'E1';
  const r2 = sj2.serialize(e2);
  check(r2.json.stack === raw, `no errorStack option with allowErrorProps('stack'): expected the raw stack unchanged ${J(raw)}, observed ${J(r2.json.stack)}`);
  const o = rt(sj2, e2);
  check(o instanceof Error && o.code === 'E1' && o.stack === raw, `no errorStack option: round trip must keep allowed props code/stack unchanged, observed code=${J(o.code)} stack=${J(o.stack)}`);
  process.exit(0);
});
