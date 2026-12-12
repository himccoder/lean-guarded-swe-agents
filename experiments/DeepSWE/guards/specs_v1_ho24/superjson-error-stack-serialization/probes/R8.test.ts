import { it } from 'vitest';
import { mk, mkErr, eq, fail } from './zz_guard_lib';

const cwd = process.cwd();
const stack = ['Error: boom', `    at foo (${cwd}/src/dir/a.ts:10:5)`, `    at ${cwd}/lib/b.js:7:7`, '    at ext (/opt/other/c.js:1:2)'].join('\n');
const strLines = (o: any) => {
  const sj = mk({ mode: 'string', ...o });
  sj.allowErrorProps('stack');
  return (sj.serialize(mkErr('boom', stack)) as any).json.stack.split('\n') as string[];
};
const frmLines = (o: any) => {
  const sj = mk({ mode: 'frames', ...o });
  sj.allowErrorProps('stackFrames');
  return (sj.serialize(mkErr('boom', stack)) as any).json.stackFrames.map((f: any) => f.raw) as string[];
};
const none = ['Error: boom', `at foo (${cwd}/src/dir/a.ts:10:5)`, `at ${cwd}/lib/b.js:7:7`, 'at ext (/opt/other/c.js:1:2)'];

for (const [name, fn] of [['string', strLines], ['frames', frmLines]] as const) {
  it(`${name} mode: redactPaths default / 'none' / unknown value leave paths untouched`, () => {
    eq(fn({}), none, 'default');
    eq(fn({ redactPaths: 'none' }), none, "'none'");
    eq(fn({ redactPaths: 'bogus' }), none, "'bogus'");
  });
  it(`${name} mode: redactPaths 'basename' keeps only the filename (with line:col) of every path`, () => {
    const out = fn({ redactPaths: 'basename' });
    eq(out[0], 'Error: boom', 'header');
    if (!out[1].includes('a.ts:10:5') || out[1].includes('/dir/') || out[1].includes(cwd)) fail(`frame 1 should keep only "a.ts:10:5" as path, got ${JSON.stringify(out[1])}`);
    if (!out[2].includes('b.js:7:7') || out[2].includes('/lib/') || out[2].includes(cwd)) fail(`frame 2 should keep only "b.js:7:7" as path, got ${JSON.stringify(out[2])}`);
    if (!out[3].includes('c.js:1:2') || out[3].includes('/opt/')) fail(`frame 3 should keep only "c.js:1:2" as path, got ${JSON.stringify(out[3])}`);
  });
  it(`${name} mode: redactPaths 'strip_cwd' removes the cwd (${cwd}) prefix but leaves paths outside cwd`, () => {
    const out = fn({ redactPaths: 'strip_cwd' });
    eq(out[0], 'Error: boom', 'header');
    if (out[1].includes(cwd) || !out[1].includes('src/dir/a.ts:10:5')) fail(`frame 1 should be relative to cwd, got ${JSON.stringify(out[1])}`);
    if (out[2].includes(cwd) || !out[2].includes('lib/b.js:7:7')) fail(`frame 2 should be relative to cwd, got ${JSON.stringify(out[2])}`);
    eq(out[3], 'at ext (/opt/other/c.js:1:2)', 'path outside cwd');
  });
}
