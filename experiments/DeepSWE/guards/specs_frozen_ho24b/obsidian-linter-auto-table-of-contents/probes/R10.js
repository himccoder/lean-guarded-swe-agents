const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const hs = ['A', '### B', '#### C', 'D'];
  const run = (opts, markers, indents, label, hsx = hs) => {
    const r = L.anchors(ctx, L.doc(hsx), opts);
    if (r.err) { msgs.push(`${label} ${L.J(opts)}: ${r.err}`); return; }
    const got = r.p.items;
    if (got.length !== indents.length) { msgs.push(`${label} ${L.J(opts)}: expected ${indents.length} items, got ${got.length}`); return; }
    const gi = got.map((i) => i.indent), gm = got.map((i) => i.marker);
    if (L.J(gi) !== L.J(indents)) msgs.push(`${label} ${L.J(opts)}: expected indents ${L.J(indents)} (spaces per nesting level), got ${L.J(gi)}`);
    const okM = markers.map((m, k) => (m instanceof RegExp ? m.test(gm[k]) : m === gm[k]));
    if (okM.includes(false)) msgs.push(`${label} ${L.J(opts)}: expected list markers ${markers.map(String).join(' ')}, got ${L.J(gm)}`);
  };
  const dash = ['-', '-', '-', '-'];
  run({}, dash, [0, 2, 4, 0], 'defaults (bullet, "-", indentSize 2):');
  run({bulletMarker: '*'}, ['*', '*', '*', '*'], [0, 2, 4, 0], 'bulletMarker:');
  run({bulletMarker: '+', indentSize: 4}, ['+', '+', '+', '+'], [0, 4, 8, 0], 'bulletMarker+indentSize:');
  run({listStyle: 'bullet', orderedListStyle: 'increment'}, dash, [0, 2, 4, 0], 'listStyle=bullet ignores orderedListStyle:');
  run({listStyle: 'number'}, ['1.', '1.', '1.', '1.'], [0, 2, 4, 0], 'number, default always-one:');
  run({listStyle: 'number', orderedListStyle: 'always-one', bulletMarker: '*'}, ['1.', '1.', '1.', '1.'], [0, 2, 4, 0], 'number ignores bulletMarker:');
  run({listStyle: 'number', orderedListStyle: 'increment'}, ['1.', '2.', '3.', '4.'], [0, 2, 4, 0], 'number, increment across all items (nested too):');
  run({listStyle: 'number', orderedListStyle: 'increment', indentSize: 4}, ['1.', '2.', '3.', '4.'], [0, 4, 8, 0], 'number, increment, indentSize 4:');
  run({minLevel: 3}, ['-', '-'], [0, 2], 'minLevel=3 nesting is relative:', ['## X', '### A', '#### B']);
  return msgs;
};
