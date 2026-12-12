const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const input = '# Doc\n\n<!-- toc -->\n\n<!-- /toc -->\n\n## A\n\n### B\n';
  const r = L.anchors(ctx, input, {});
  if (r.err) return ['AutoToc.getRule().apply on ' + L.J(input) + ' failed: ' + r.err];
  if (L.J(r.anchors) !== L.J(['a', 'b'])) msgs.push(`simplest example ${L.J(input)}: expected TOC items linking to #a and #b, got ${L.J(r.anchors)}`);
  if (ctx.rule.apply(input) !== r.out) msgs.push('rule.apply(text) without an options argument must behave like default options');
  return msgs;
};
