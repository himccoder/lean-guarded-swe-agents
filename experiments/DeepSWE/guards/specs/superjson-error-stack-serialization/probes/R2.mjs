import { fail, check, load, withStack, mk, run, J, ann } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const stack = 'Error: boom\n    at a (/x/a.js:1:1)\n    at b (/x/b.js:2:2)';
  const cfgs = [{}, { mode: 'bogus' }, { mode: 'off' }, { mode: 'string', maxStackLines: 0 }, { mode: 'string', maxStackLines: -1 }, { mode: 'string', maxStackLines: 2.5 }, { mode: 'frames', maxStackLines: 0 }, { mode: 'frames', maxStackLines: 1.5 }];
  for (const c of cfgs) {
    const sj = mk(SuperJSON, c, 'stack', 'stackFrames');
    const r = sj.serialize(withStack('boom', stack));
    check(r.json.stack == null && r.json.stackFrames == null, `new SuperJSON({errorStack:${J(c)}}) with allowErrorProps('stack','stackFrames'): expected behaving like mode=off (no stack data serialized), observed json=${J(r.json)}`);
    check(ann(r) === 'Error', `errorStack ${J(c)}: expected annotation 'Error' (like mode=off), observed ${J(r.meta)}`);
  }
  process.exit(0);
});
