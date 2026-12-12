const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const table = [
    ['Hello World', 'hello-world'],
    ['Hello,   World!', 'hello-world'],
    ['Foo_Bar baz-qux', 'foo_bar-baz-qux'],
    ['Café Au Lait', 'caf-au-lait'],
    ['(Parenthesized) Heading!', 'parenthesized-heading'],
    ['-- Dashes --', 'dashes'],
    ['Title ##', 'title'],
    ['Step 1: Install', 'step-1-install'],
    ['See [the docs](https://example.com/a-b) now', 'see-the-docs-now'],
    ['Go to [[Some Page|the alias]]', 'go-to-the-alias'],
    ['Via [[Plain Page]] ok', 'via-plain-page-ok'],
    ['Look ![[pic.png]] here', 'look-here'],
    ['Look ![alt text](x.png) here', 'look-here'],
    ['Look ![[pic.png]]', 'look'],
    ['Some **bold** and _emphasized_ word', 'some-bold-and-emphasized-word'],
  ];
  for (const [h, a] of table) L.expectAnchors(ctx, msgs, [h], [a], {}, 'anchor:');
  return msgs;
};
