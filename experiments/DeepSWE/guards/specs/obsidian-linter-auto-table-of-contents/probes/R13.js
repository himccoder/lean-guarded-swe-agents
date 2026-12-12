const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const docs = [
    ['Intro\n\n<!-- toc -->\n\n<!-- /toc -->\n\nText\n\n## A\n\n### B\n\n## A\n', {}],
    ['Intro\n\n<!-- toc -->\nOLD\n<!-- /toc -->\nText\n\n## A\n\n### B\n', {title: 'Contents', listStyle: 'number', orderedListStyle: 'increment'}],
    ['<!-- toc -->\n<!-- /toc -->\nText\n\n## A {#aa}\n\n## A {#aa}\n', {useExplicitIds: true, bulletMarker: '*', indentSize: 4}],
    ['Intro\n\n<!-- toc -->\n\n## A\n\nBody\n\n### B\n', {title: 'T', stripFormattingInToc: true}],
    ['<!-- toc -->\n<!-- /toc -->\nText\n\n## Keep\n\n## Drop\n', {excludeHeadings: ['drop']}],
  ];
  for (const [d, o] of docs) {
    const out = ctx.apply(d, o);
    const out2 = ctx.apply(out, o);
    if (out2 !== out) msgs.push(`applying the rule twice (options ${L.J(o)}) is not stable: input ${L.J(d)}, first ${L.J(out)}, second ${L.J(out2)}`);
  }
  // update after the headings change
  const first = ctx.apply('Intro\n\n<!-- toc -->\n\n<!-- /toc -->\n\nText\n\n## Alpha\n\n## Beta\n', {});
  const edited = first.replace('\n## Alpha\n', '\n## Gamma\n');
  const r = L.anchors(ctx, edited, {});
  if (r.err) msgs.push('update scenario: ' + r.err);
  else {
    if (L.J(r.anchors) !== L.J(['gamma', 'beta'])) msgs.push(`after renaming heading Alpha to Gamma the TOC must list #gamma and #beta, got ${L.J(r.anchors)}`);
    if (r.out.includes('(#alpha)')) msgs.push('stale TOC entry (#alpha) was not removed on update');
    if (r.p.before.join('\n') !== 'Intro\n') msgs.push('text before the start marker changed: ' + L.J(r.p.before));
    const tail = r.p.after.join('\n').replace(/^\n+/, '');
    if (tail !== 'Text\n\n## Gamma\n\n## Beta\n') msgs.push('text after the end marker changed: ' + L.J(tail));
  }
  return msgs;
};
