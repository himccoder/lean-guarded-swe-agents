const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const lv = (n) => '#'.repeat(n) + ' L' + n;
  const all = [1, 2, 3, 4, 5, 6].map(lv);
  const d = (hs, extra) => '<!-- toc -->\n\n<!-- /toc -->\n\n' + hs.join('\n\n') + '\n' + (extra || '');
  const run = (text, opts, expected, label) => {
    const r = L.anchors(ctx, text, opts);
    if (r.err) { msgs.push(`${label}: ${r.err}`); return; }
    if (L.J(r.anchors) !== L.J(expected)) msgs.push(`${label} (options ${L.J(opts)}): expected TOC anchors ${L.J(expected)}, got ${L.J(r.anchors)}`);
  };
  run(d(all), {}, ['l2', 'l3', 'l4', 'l5', 'l6'], 'defaults minLevel=2,maxLevel=6');
  run(d(all), {minLevel: 3, maxLevel: 4}, ['l3', 'l4'], 'minLevel=3,maxLevel=4');
  run(d(all), {minLevel: 1, maxLevel: 2}, ['l1', 'l2'], 'minLevel=1,maxLevel=2');
  run(d(all), {minLevel: 1}, ['l1', 'l2', 'l3', 'l4', 'l5', 'l6'], 'minLevel=1');
  run(d(['## Two', '### Three'], '\nSetext Two\n----------\n\nSetext One\n==========\n\n## Last\n'), {minLevel: 1}, ['two', 'three', 'last'], 'setext headings are not included');
  run('<!-- toc -->\n\n- [Stale](#stale)\n\n## Inside Region\n\n<!-- /toc -->\n\n## Outside\n', {}, ['outside'], 'heading inside the TOC region is excluded');
  return msgs;
};
