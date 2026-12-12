const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  L.expectAnchors(ctx, msgs, ['Foo', 'Foo', '### Foo', 'Bar', 'Foo', 'Foo!'], ['foo', 'foo-1', 'foo-2', 'bar', 'foo-3', 'foo-4'], {}, 'dedupe:');
  L.expectAnchors(ctx, msgs, ['Foo', 'Foo'], ['foo', 'foo-1'], {listStyle: 'number', useExplicitIds: true}, 'dedupe with other options:');
  return msgs;
};
