const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const docs = [
    '# T\n\n## A\n\ntext\n\n### B\n',
    '## A\n\n<!-- /toc -->\n\n## B\n',
    '## A\n\n### B',
    '<!-- table of contents -->\n\n## A\n',
    '## A\n\n- [A](#a)\n',
  ];
  for (const d of docs) for (const o of [{}, {title: 'Contents', listStyle: 'number'}, {minLevel: 1}]) {
    const out = ctx.apply(d, o);
    if (out !== d) msgs.push(`input without a start marker ${L.J(d)} with options ${L.J(o)} must be returned unchanged, got ${L.J(out)}`);
  }
  return msgs;
};
