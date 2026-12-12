const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const input = 'Intro\n\n<!-- toc -->\n\n## A\n\nBody text\n\n### B\n';
  const out = ctx.apply(input, {});
  const p = L.parse(out);
  if (p.err) return [`input ${L.J(input)} (no end marker): ${p.err}; output ${L.J(out)}`];
  if (L.J(p.items.map((i) => i.anchor)) !== L.J(['a', 'b'])) msgs.push(`missing end marker: expected TOC items #a and #b between the markers, got ${L.J(p.items.map((i) => i.anchor))}`);
  const after = p.after.join('\n');
  const iA = after.indexOf('## A'), iB = after.indexOf('Body text'), iC = after.indexOf('### B');
  if (!(iA >= 0 && iB > iA && iC > iB)) msgs.push(`missing end marker: the original content ("## A", "Body text", "### B") must remain, in order, after the inserted end marker; got ${L.J(out)}`);
  if (L.J(p.before) !== L.J(['Intro', ''])) msgs.push('text before the start marker must be unchanged, got ' + L.J(p.before));
  if ((out.match(/<!--\s*\/\s*toc\s*-->/gi) || []).length !== 1) msgs.push('expected exactly one end marker to be inserted');
  const out2 = ctx.apply(out, {});
  if (out2 !== out) msgs.push('applying the rule again to its own output changed it: ' + L.J(out2));
  return msgs;
};
