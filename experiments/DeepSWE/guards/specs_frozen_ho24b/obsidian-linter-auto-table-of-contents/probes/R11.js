const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const hs = ['Intro', 'INTRO', 'A.B', 'AxB', 'Appendix A', 'APPENDIX B', 'Keep'];
  const t = (opts, exp, label) => L.expectAnchors(ctx, msgs, hs, exp, opts, label);
  t({}, ['intro', 'intro-1', 'a-b'.replace('-', ''), 'axb', 'appendix-a', 'appendix-b', 'keep'], 'no exclusions:');
  t({excludeHeadings: ['intro', 'a.b']}, ['axb', 'appendix-a', 'appendix-b', 'keep'], 'literals, case-insensitive, "." is not a wildcard:');
  t({excludeHeadings: ['/^APP.*$/']}, ['intro', 'intro-1', 'ab', 'axb', 'keep'], 'regex, case-insensitive:');
  t({excludeHeadings: ['KEEP', '/^app.*$/', 'Intro']}, ['ab', 'axb'], 'literal + regex combined:');
  t({excludeHeadings: ['keep'], listStyle: 'number', minLevel: 2}, ['intro', 'intro-1', 'ab', 'axb', 'appendix-a', 'appendix-b'], 'with other options:');
  return msgs;
};
