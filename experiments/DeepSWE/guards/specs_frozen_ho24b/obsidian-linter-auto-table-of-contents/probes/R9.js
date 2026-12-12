const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  L.expectAnchors(ctx, msgs, ['Alpha {#my-id}', 'Beta', 'Gamma {#my-id}'], ['my-id', 'beta', 'my-id-1'], {useExplicitIds: true}, 'explicit ids:');
  L.expectAnchors(ctx, msgs, ['Alpha {#my-id}'], ['alpha-my-id'], {}, 'useExplicitIds=false (default):');
  L.expectAnchors(ctx, msgs, ['Alpha {#my-id}'], ['alpha-my-id'], {useExplicitIds: false}, 'useExplicitIds=false:');
  return msgs;
};
