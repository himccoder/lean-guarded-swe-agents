const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const run = (text, opts, expected, label) => {
    const r = L.anchors(ctx, text, opts);
    if (r.err) { msgs.push(`${label}: ${r.err}`); return; }
    if (L.J(r.anchors) !== L.J(expected)) msgs.push(`${label}: expected TOC anchors ${L.J(expected)}, got ${L.J(r.anchors)}`);
    return r;
  };
  const T = '<!-- toc -->\n\n<!-- /toc -->\n\n';
  run('---\ntitle: x\n# Yaml Comment\n## Yaml Two\n---\n' + T + '## Alpha\n', {minLevel: 1}, ['alpha'], 'headings in YAML front matter are ignored');
  const r = run(T + '## Alpha\n\n```bash\n## Alpha\n# Fenced\n```\n\n## Beta\n', {minLevel: 1}, ['alpha', 'beta'], 'headings in fenced code blocks are ignored (and do not cause alpha-1)');
  if (r && !r.out.includes('```bash\n## Alpha\n# Fenced\n```')) msgs.push('fenced code block content was modified');
  run(T + '## Alpha\n\n$$\n## Alpha\n# Math\n$$\n\n## Beta\n', {minLevel: 1}, ['alpha', 'beta'], 'headings in math blocks are ignored (and do not cause alpha-1)');
  run('---\nk: v\n# c\n---\n' + T + '## Alpha\n\n```\n## Code\n```\n\n$$\n## Math\n$$\n\n### Beta\n', {}, ['alpha', 'beta'], 'yaml, code and math together');
  return msgs;
};
