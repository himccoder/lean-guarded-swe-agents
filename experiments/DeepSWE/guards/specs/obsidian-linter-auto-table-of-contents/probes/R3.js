const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const base = (extra) => `# Doc\n\n<!-- toc -->\nOLD\n<!-- /toc -->\nNext line\n\n## A\n\n### B\n`;
  for (const o of [{}, {title: 'Contents'}, {title: 'My Title', listStyle: 'number'}]) {
    const out = ctx.apply(base(), o);
    const p = L.parse(out);
    const lab = `options ${L.J(o)}, output ${L.J(out)}`;
    if (p.err) { msgs.push(lab + ': ' + p.err); continue; }
    const r = p.region;
    if (r[0] !== '') msgs.push(`${lab}: the line right after the start marker must be blank`);
    if (r[r.length - 1] !== '') msgs.push(`${lab}: the line right before the end marker must be blank`);
    if (p.after[0] !== '' || p.after[1] !== 'Next line') msgs.push(`${lab}: the end marker must be followed by a blank line, then the original next line "Next line"`);
    if (out.includes('OLD')) msgs.push(`${lab}: old region content not replaced`);
    if (o.title) {
      if (!(r[1] || '').includes(o.title) || r[2] !== '') msgs.push(`${lab}: expected the title line ${L.J(o.title)} directly after the blank line following the start marker, then a blank line before the list`);
      if (L.ITEM.test(r[1] || '')) msgs.push(`${lab}: title line must not be a list item`);
      if (!r[3] || !L.ITEM.test(r[3])) msgs.push(`${lab}: the list must start right after the blank line that follows the title`);
    } else if (!r[1] || !L.ITEM.test(r[1])) msgs.push(`${lab}: the list must start right after the blank line that follows the start marker`);
    if (p.items.length !== 2) msgs.push(`${lab}: expected 2 list items, got ${p.items.length}`);
  }
  return msgs;
};
