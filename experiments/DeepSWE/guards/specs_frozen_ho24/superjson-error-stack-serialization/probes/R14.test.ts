import { it } from 'vitest';
import { mk, mkErr, eq, fail, rootAnn } from './zz_guard_lib';

const S = 'Error: boom\n    at a (/x/a.ts:1:1)\n    at b (/x/b.ts:2:2)';

it('options are normalised once at construction: mutating the options object afterwards has no effect', () => {
  const opts: any = { mode: 'string', maxStackLines: 2, sanitizeMessage: true, includeCauses: 'direct', classFilter: ['Error'] };
  const sj = mk(opts);
  sj.allowErrorProps('stack');
  opts.mode = 'off';
  opts.maxStackLines = 99;
  opts.sanitizeMessage = false;
  opts.includeCauses = 'none';
  opts.classFilter.length = 0;
  opts.classFilter.push('Other');
  const e = mkErr('mail a@b.co', S, undefined, Error, { cause: new Error('c') });
  const res: any = sj.serialize(e);
  eq(rootAnn(res), 'Error/stack', 'annotation after mutating options');
  eq(res.json.stack, 'Error: boom\nat a (/x/a.ts:1:1)', 'stack after mutating options');
  eq(res.json.message, 'mail [redacted]', 'message after mutating options');
  eq(res.json.cause?.message, 'c', 'cause after mutating options');
});
