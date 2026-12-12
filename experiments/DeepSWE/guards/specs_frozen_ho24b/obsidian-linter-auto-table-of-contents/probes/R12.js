const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const h = '## A **bold** and _it_ and ~~del~~';
  const line = (o) => { const r = L.anchors(ctx, L.doc([h]), o); return r; };
  const t = line({stripFormattingInToc: true}), f = line({stripFormattingInToc: false}), d = line({});
  for (const r of [t, f, d]) if (r.err) return ['stripFormattingInToc scenario failed: ' + r.err];
  const tt = t.p.items[0].text, ft = f.p.items[0].text, dt = d.p.items[0].text;
  if (/\*|~~|_it_/.test(tt) || !/bold/.test(tt) || !/del/.test(tt)) msgs.push('stripFormattingInToc=true: expected link text without formatting marks but with the words bold/it/del, got ' + L.J(tt));
  if (!ft.includes('**bold**')) msgs.push('stripFormattingInToc=false: expected the heading formatting (**bold**) to be kept in the TOC item, got ' + L.J(ft));
  if (dt !== ft) msgs.push('default stripFormattingInToc must be false (same output as explicit false)');
  const at = t.p.items[0].anchor, af = f.p.items[0].anchor;
  if (at !== af) msgs.push(`the anchor must not depend on stripFormattingInToc: ${at} vs ${af}`);
  return msgs;
};
