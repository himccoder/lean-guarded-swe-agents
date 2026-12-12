import { check, load, run, J, eq, lines } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const cwd = process.cwd();
  const H = 'Error: boom';
  const pa = 'at a (/opt/zz/mod/a.js:1:1)';
  const st = [H, pa, 'at b (/opt/zz/mod/b.js:2:2)'].join('\n');
  for (const mode of ['string', 'frames']) {
    let got = lines(SuperJSON, { redactPaths: 'basename' }, st, mode);
    check(Array.isArray(got) && got.length === 3 && got[0] === H && got[1].includes('a.js') && got[2].includes('b.js') && !got.join('\n').includes('/opt/zz'), `errorStack {mode:'${mode}', redactPaths:'basename'}: expected 3 lines, header unchanged, frames keeping only file names a.js / b.js (no '/opt/zz/mod' directories), observed ${J(got)}`);
    for (const rp of [undefined, 'bogus']) {
      got = lines(SuperJSON, rp ? { redactPaths: rp } : {}, st, mode);
      check(eq(got, st.split('\n')), `errorStack {mode:'${mode}', redactPaths:${J(rp)}}: expected paths untouched ${J(st.split('\n'))}, observed ${J(got)}`);
    }
    const st2 = [H, `at c (${cwd}/lib/mod/c.js:1:1)`, 'at d (/opt/zz/mod/d.js:2:2)'].join('\n');
    got = lines(SuperJSON, { redactPaths: 'strip_cwd' }, st2, mode);
    check(Array.isArray(got) && got.length === 3 && got[1].includes('lib/mod/c.js') && !got[1].includes(cwd) && got[2].includes('d.js'), `errorStack {mode:'${mode}', redactPaths:'strip_cwd'} with process.cwd()=${cwd}: expected the cwd prefix removed from the frame in cwd (still containing 'lib/mod/c.js') and the other frame kept, observed ${J(got)}`);
  }
  // interaction with stripInternalFrames: string mode redacts BEFORE stripping, frames mode strips BEFORE redacting
  const st3 = [H, 'at x (/opt/zz/src/index.ts:1:1)', 'at y (/opt/zz/lib/q.js:2:2)'].join('\n');
  const opts = { redactPaths: 'basename', stripInternalFrames: 'superjson' };
  let got = lines(SuperJSON, opts, st3, 'string');
  check(Array.isArray(got) && got.length === 3 && got[1].includes('index.ts') && got[2].includes('q.js'), `string mode ${J(opts)}: order is redactPaths -> ... -> stripInternalFrames, so after basename redaction the 'src/index.ts' frame no longer contains 'src/index.ts' and is NOT stripped; expected 3 lines (frame with index.ts kept), observed ${J(got)}`);
  got = lines(SuperJSON, opts, st3, 'frames');
  check(Array.isArray(got) && got.length === 2 && got[1].includes('q.js'), `frames mode ${J(opts)}: order is stripInternalFrames -> redactPaths, so the 'src/index.ts' frame is stripped before redaction; expected 2 raw lines [header, q.js frame], observed ${J(got)}`);
  process.exit(0);
});
