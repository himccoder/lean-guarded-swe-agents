import { it } from 'vitest';
import { mk, mkErr, eq } from './zz_guard_lib';

const RAW = 'see http://example.com/a?b=1 and https://sub.example.org/x, mail a.b@c.co at 10.0.0.1 now';
const SAN = 'see [redacted] and [redacted], mail [redacted] at [redacted] now';
const STK = 'Error: x\n    at a (/x/a.ts:1:1)';

for (const mode of ['string', 'frames']) {
  const mkSj = (o: any = {}) => {
    const sj = mk({ mode, ...o });
    sj.allowErrorProps('stack', 'stackFrames');
    return sj;
  };
  it(`${mode} mode, sanitizeMessage:true: URLs (http/https), emails and IPv4 in the message become [redacted]`, () => {
    const res: any = mkSj({ sanitizeMessage: true }).serialize(mkErr(RAW, STK));
    eq(res.json.message, SAN, 'json.message');
  });
  it(`${mode} mode: sanitizeMessage defaults to false`, () => {
    const res: any = mkSj().serialize(mkErr(RAW, STK));
    eq(res.json.message, RAW, 'json.message');
    const res2: any = mkSj({ sanitizeMessage: false }).serialize(mkErr(RAW, STK));
    eq(res2.json.message, RAW, 'json.message with sanitizeMessage:false');
  });
  it(`${mode} mode, sanitizeMessage:true: kept cause messages are sanitised too (direct and deep)`, () => {
    for (const includeCauses of ['direct', 'deep']) {
      const sj = mkSj({ sanitizeMessage: true, includeCauses });
      const e: any = mkErr('top http://x.io', STK, undefined, Error, { cause: new Error('cause 1.2.3.4 and u@v.io') });
      const back: any = sj.parse(sj.stringify(e));
      eq(back.message, 'top [redacted]', `${includeCauses}: message`);
      eq(back.cause?.message, 'cause [redacted] and [redacted]', `${includeCauses}: cause message`);
    }
  });
  it(`${mode} mode, sanitizeMessage:true + includeCauses:'deep': every cause level is sanitised`, () => {
    const sj = mkSj({ sanitizeMessage: true, includeCauses: 'deep' });
    const c3 = new Error('c3 8.8.8.8');
    const c2 = new Error('c2 http://a.b', { cause: c3 });
    const e: any = new Error('c1 x@y.zz', { cause: c2 });
    const back: any = sj.parse(sj.stringify(e));
    eq([back.message, back.cause?.message, back.cause?.cause?.message], ['c1 [redacted]', 'c2 [redacted]', 'c3 [redacted]'], 'messages');
  });
}
