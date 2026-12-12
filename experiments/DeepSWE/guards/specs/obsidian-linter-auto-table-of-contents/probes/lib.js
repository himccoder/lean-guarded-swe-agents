const S = /^\s*<!--\s*toc\s*-->\s*$/i;
const E = /^\s*<!--\s*\/\s*toc\s*-->\s*$/i;
const ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/;
const ANCH = /\(#([^()\s]*)\)\s*$/;

function parse(out) {
  const lines = out.split('\n');
  const s = lines.findIndex((l) => S.test(l));
  if (s < 0) return {err: 'no start marker line "<!-- toc -->" in output'};
  let e = -1;
  for (let i = s + 1; i < lines.length; i++) if (E.test(lines[i])) { e = i; break; }
  if (e < 0) return {err: 'no end marker line "<!-- /toc -->" after the start marker in output'};
  const region = lines.slice(s + 1, e);
  const items = [];
  for (const l of region) {
    const m = ITEM.exec(l);
    if (!m) continue;
    const a = ANCH.exec(m[3]);
    items.push({indent: m[1].length, marker: m[2], text: m[3], anchor: a ? a[1] : null, raw: l});
  }
  return {lines, s, e, region, items, before: lines.slice(0, s), after: lines.slice(e + 1)};
}

const doc = (headings, o = {}) => (o.pre || '') + '<!-- toc -->\n\n<!-- /toc -->\n\n' + headings.map((h) => (/^#/.test(h) ? h : '## ' + h)).join('\n\n') + '\n';

function anchors(ctx, text, opts) {
  const out = ctx.apply(text, opts);
  const p = parse(out);
  if (p.err) return {err: p.err + '\n--- output ---\n' + out.slice(0, 300), out};
  const bad = p.items.find((i) => i.anchor === null);
  if (bad) return {err: 'list item has no "(#anchor)" link at its end: ' + JSON.stringify(bad.raw), out};
  return {anchors: p.items.map((i) => i.anchor), p, out};
}

const J = (x) => JSON.stringify(x);
function expectAnchors(ctx, msgs, headings, expected, opts, label) {
  const r = anchors(ctx, doc(headings), opts);
  if (r.err) { msgs.push(`${label || ''} headings ${J(headings)} options ${J(opts || {})}: ${r.err}`); return r; }
  if (J(r.anchors) !== J(expected)) msgs.push(`${label || ''} headings ${J(headings)} options ${J(opts || {})}: expected anchors ${J(expected)}, got ${J(r.anchors)}`);
  return r;
}
module.exports = {parse, doc, anchors, expectAnchors, J, S, E, ITEM};
