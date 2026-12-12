import { it } from 'vitest';
import { mk, mkErr, eq, fail, rootAnn } from './zz_guard_lib';

const S = 'Error: boom\n    at foo (/x/src/a.ts:1:1)\n\tat bar (/x/src/b.ts:2:2)';
const SC = 'Error: boom\r\n    at foo (/x/src/a.ts:1:1)\r\n\tat bar (/x/src/b.ts:2:2)\rat baz (/x/src/c.ts:3:3)';

it("string mode: annotation 'Error/stack', header kept, leading whitespace of non-header lines trimmed by default", () => {
  const sj = mk({ mode: 'string' });
  sj.allowErrorProps('stack');
  const res: any = sj.serialize(mkErr('boom', S));
  eq(rootAnn(res), 'Error/stack', 'annotation');
  eq(res.json.stack, 'Error: boom\nat foo (/x/src/a.ts:1:1)\nat bar (/x/src/b.ts:2:2)', 'json.stack');
  eq([res.json.name, res.json.message], ['Error', 'boom'], 'name/message');
});

it('string mode: round trip restores an Error whose stack is the processed string', () => {
  const sj = mk({ mode: 'string' });
  sj.allowErrorProps('stack');
  const back: any = sj.parse(sj.stringify(mkErr('boom', S)));
  if (!(back instanceof Error)) fail('deserialised value is not an Error');
  eq(back.stack, 'Error: boom\nat foo (/x/src/a.ts:1:1)\nat bar (/x/src/b.ts:2:2)', 'deserialised stack');
  eq(back.message, 'boom', 'message');
});

it("string mode: trimLeadingWhitespace:false preserves leading whitespace verbatim", () => {
  const sj = mk({ mode: 'string', trimLeadingWhitespace: false });
  sj.allowErrorProps('stack');
  const res: any = sj.serialize(mkErr('boom', S));
  eq(res.json.stack, S, 'json.stack');
  eq(rootAnn(res), 'Error/stack', 'annotation');
});

it("string mode: stack is not serialised when 'stack' is not allowed", () => {
  const sj = mk({ mode: 'string' });
  const res: any = sj.serialize(mkErr('boom', S));
  if (res.json.stack !== undefined) fail(`expected no json.stack but got ${JSON.stringify(res.json.stack)}`);
});

it('normalizeNewlines:true converts CRLF and lone CR to LF', () => {
  const sj = mk({ mode: 'string', normalizeNewlines: true });
  sj.allowErrorProps('stack');
  const res: any = sj.serialize(mkErr('boom', SC));
  eq(
    res.json.stack,
    'Error: boom\nat foo (/x/src/a.ts:1:1)\nat bar (/x/src/b.ts:2:2)\nat baz (/x/src/c.ts:3:3)',
    'json.stack'
  );
});

it('normalizeNewlines:true with trimLeadingWhitespace:false gives LF-only stack with indentation preserved', () => {
  const sj = mk({ mode: 'string', normalizeNewlines: true, trimLeadingWhitespace: false });
  sj.allowErrorProps('stack');
  const res: any = sj.serialize(mkErr('boom', SC));
  eq(
    res.json.stack,
    'Error: boom\n    at foo (/x/src/a.ts:1:1)\n\tat bar (/x/src/b.ts:2:2)\nat baz (/x/src/c.ts:3:3)',
    'json.stack'
  );
});
