const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const variants = [['<!--toc-->', '<!--/toc-->'], ['<!--  TOC  -->', '<!--  /TOC  -->'], ['<!-- Toc -->', '<!-- /Toc -->'], ['<!--\ttoc\t-->', '<!--\t/toc\t-->'], ['  <!-- toc -->  ', '  <!-- /toc -->  ']];
  for (const [s, e] of variants) {
    const input = `${s}\nSTALE LINE\n${e}\n\n## Alpha\n`;
    const out = ctx.apply(input, {});
    const p = L.parse(out);
    if (p.err) { msgs.push(`markers ${L.J(s)} / ${L.J(e)}: ${p.err}`); continue; }
    if (out.includes('STALE LINE') || L.J(p.items.map((i) => i.anchor)) !== L.J(['alpha'])) msgs.push(`markers ${L.J(s)} / ${L.J(e)}: expected the region to be replaced by a TOC with one item linking to #alpha; got ${L.J(out)}`);
  }
  // first start marker + first end marker after it; a stray end marker before the start is not the end; later regions untouched
  const input = 'Intro\n<!-- /toc -->\n<!-- toc -->\nSTALE LINE\n<!-- /toc -->\nMiddle\n<!-- toc -->\nKEEP-ME\n<!-- /toc -->\n\n## Heading One\n';
  const out = ctx.apply(input, {});
  if (!out.startsWith('Intro\n<!-- /toc -->\n<!-- toc -->\n')) msgs.push('text before the first start marker (including an end marker that precedes it) must be left as is; got ' + L.J(out.slice(0, 80)));
  if (out.includes('STALE LINE')) msgs.push('the region from the first start marker to the first end marker after it was not replaced (STALE LINE remains)');
  if (!out.includes('KEEP-ME')) msgs.push('content of a second <!-- toc --> region (after the first end marker) must not be touched, but KEEP-ME is gone');
  const n = (out.match(/\(#heading-one\)/g) || []).length;
  if (n !== 1) msgs.push(`expected exactly one TOC item for "Heading One" (only the first region is generated), found ${n}`);
  return msgs;
};
