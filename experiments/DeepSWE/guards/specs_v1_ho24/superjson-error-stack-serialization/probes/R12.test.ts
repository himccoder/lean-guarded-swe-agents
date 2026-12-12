import { it } from 'vitest';
import { mk, mkErr, eq, fail, rootAnn } from './zz_guard_lib';

const STK = 'Error: call http://x.io now\n    at f (/home/u/a.ts:1:1)\n    at g (/home/u/b.ts:2:2)';

function setup(mode: string, extra: any = {}) {
  const sj: any = mk({ mode, sanitizeMessage: true, redactPaths: 'basename', includeCauses: 'direct', ...extra });
  sj.allowErrorProps('stack', 'stackFrames');
  const calls: any[] = [];
  return { sj, calls };
}
const mkE = (name?: string, Ctor: any = Error) =>
  mkErr('call http://x.io now', STK, name, Ctor, { cause: new Error('inner') });

it('registerErrorStackProcessor exists as an instance method', () => {
  const sj: any = mk({ mode: 'string' });
  if (typeof sj.registerErrorStackProcessor !== 'function') fail('SuperJSON instance has no registerErrorStackProcessor(className, fn) method');
});

for (const mode of ['string', 'frames']) {
  it(`${mode} mode: hook receives the complete serialized error AFTER stack processing, path redaction, sanitization and cause inclusion`, () => {
    const { sj, calls } = setup(mode);
    sj.registerErrorStackProcessor('Error', (o: any) => {
      calls.push(JSON.parse(JSON.stringify(o)));
      return o;
    });
    sj.serialize(mkE());
    const c = calls.find(x => x.message && x.message.startsWith('call'));
    if (!c) fail(`hook was not called for the Error (calls: ${JSON.stringify(calls).slice(0, 200)})`);
    eq([c.name, c.message], ['Error', 'call [redacted] now'], 'name/message seen by hook (sanitised already)');
    if (mode === 'string') {
      if (typeof c.stack !== 'string' || c.stack.includes('/home/u') || !c.stack.includes('a.ts:1:1')) fail(`hook should see processed (basename-redacted) stack, got ${JSON.stringify(c.stack)}`);
    } else {
      const raws = (c.stackFrames ?? []).map((f: any) => f.raw).join('|');
      if (!raws || raws.includes('/home/u') || !raws.includes('a.ts:1:1')) fail(`hook should see processed stackFrames, got ${JSON.stringify(c.stackFrames)}`);
    }
    if (c.cause?.message !== 'inner') fail(`hook should see the included cause, got ${JSON.stringify(c.cause)}`);
  });
  it(`${mode} mode: hook return value replaces the serialized object`, () => {
    const { sj } = setup(mode);
    sj.registerErrorStackProcessor('Error', (o: any) => {
      const { stack, stackFrames, ...rest } = o;
      return { ...rest, message: o.message + ' [hooked]', extra: 7 };
    });
    const res: any = sj.serialize(mkE());
    eq(res.json.message, 'call [redacted] now [hooked]', 'json.message (hook ran after sanitization)');
    eq(res.json.extra, 7, 'json.extra');
    if (res.json.stack !== undefined || res.json.stackFrames !== undefined) fail('stack data removed by the hook must not reappear');
    const back: any = sj.parse(sj.stringify(mkE()));
    eq(back.message, 'call [redacted] now [hooked]', 'deserialised message');
  });
}
it('hook is keyed by class name: not called for errors of another name', () => {
  const { sj, calls } = setup('string');
  sj.registerErrorStackProcessor('TypeError', (o: any) => {
    calls.push(o);
    return { ...o, message: 'HOOKED' };
  });
  const res: any = sj.serialize(mkE('RangeError'));
  if (res.json.message === 'HOOKED') fail("hook registered for 'TypeError' ran for an error named 'RangeError'");
  const res2: any = sj.serialize(mkE('TypeError', TypeError));
  eq(res2.json.message, 'HOOKED', "hook registered for 'TypeError' on a TypeError");
});
it('hooks registered on one instance do not affect another instance', () => {
  const a: any = mk({ mode: 'string' });
  const b: any = mk({ mode: 'string' });
  a.registerErrorStackProcessor('Error', (o: any) => ({ ...o, message: 'A' }));
  eq((b.serialize(mkE()) as any).json.message.startsWith('call'), true, 'second instance unaffected');
});
