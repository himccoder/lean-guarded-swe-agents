import { check, load, run, J, eq, lines } from './common.mjs';
run(async () => {
  const SuperJSON = await load();
  const H = 'Error: boom';
  const one = 'at one (node:internal/modules/cjs/loader:1:1)', two = 'at two (/app/lib/b.js:2:2)', three = 'at three (/app/lib/c.js:3:3)', four = 'at four (/app/lib/d.js:4:4)';
  const st = [H, one, two, three, four].join('\n');
  const t = (opts, mode, want, what) => {
    const got = lines(SuperJSON, opts, st, mode);
    check(eq(got, want), `errorStack {mode:'${mode}', ...${J(opts)}} on a 5-line stack (header + 4 frames): expected ${what} = ${J(want)}, observed ${J(got)}`);
  };
  for (const mode of ['string', 'frames']) {
    t({ maxStackLines: 3 }, mode, [H, one, two], 'header counted in maxStackLines:3');
    t({ maxStackLines: 1 }, mode, [H], 'header only for maxStackLines:1');
    t({ maxStackLines: 100 }, mode, [H, one, two, three, four], 'all lines');
    t({ stripInternalFrames: 'node' }, mode, [H, two, three, four], 'node:internal frame stripped');
    t({ stripInternalFrames: 'bogus' }, mode, [H, one, two, three, four], 'unknown stripInternalFrames behaves as none');
    t({}, mode, [H, one, two, three, four], 'default stripInternalFrames=none keeps everything');
    // superjson / node_and_superjson, header never removed
    const hdr = 'Error: see src/index.ts and node:internal';
    const t1 = 'at x (/app/src/transformer.ts:1:1)', t2 = 'at y (/app/src/plainer.ts:2:2)', t3 = 'at z (/app/src/index.ts:3:3)', u = 'at user (/app/lib/u.js:4:4)';
    const st2 = [hdr, t1, t2, t3, one, u].join('\n');
    const g = (o, want, what) => { const got = lines(SuperJSON, o, st2, mode); check(eq(got, want), `errorStack {mode:'${mode}', ...${J(o)}}: expected ${what} = ${J(want)}, observed ${J(got)}`); };
    g({ stripInternalFrames: 'superjson' }, [hdr, one, u], 'superjson strips src/transformer.ts, src/plainer.ts, src/index.ts frames only');
    g({ stripInternalFrames: 'node_and_superjson' }, [hdr, u], 'both kinds stripped, header kept');
    g({ stripInternalFrames: 'node' }, [hdr, t1, t2, t3, u], 'only node:internal stripped, header kept');
  }
  // order of steps: string = ... maxStackLines -> strip ; frames = ... strip -> maxStackLines
  let got = lines(SuperJSON, { maxStackLines: 3, stripInternalFrames: 'node' }, st, 'string');
  check(eq(got, [H, two]), `string mode {maxStackLines:3, stripInternalFrames:'node'} on [header, node:internal frame, two, three, four]: order is maxStackLines then stripInternalFrames; expected ${J([H, two])}, observed ${J(got)}`);
  got = lines(SuperJSON, { maxStackLines: 3, stripInternalFrames: 'node' }, st, 'frames');
  check(eq(got, [H, two, three]), `frames mode {maxStackLines:3, stripInternalFrames:'node'} on the same stack: order is stripInternalFrames then maxStackLines; expected raw lines ${J([H, two, three])}, observed ${J(got)}`);
  process.exit(0);
});
