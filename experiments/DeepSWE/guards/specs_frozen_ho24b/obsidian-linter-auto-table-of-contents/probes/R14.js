const L = require('./lib');
module.exports = (ctx) => {
  const msgs = [];
  const reg = ctx.src('rules');
  ctx.src('rules-registry');
  if (!reg.rules.includes(ctx.rule)) return ['AutoToc is not registered: its rule is missing from the rules list after importing src/rules-registry (use @RuleBuilder.register like the other rules)'];
  if (!ctx.rule.getName()) msgs.push('rule name is empty (missing locale key in src/lang/locale/en.ts?)');
  if (!ctx.rule.getDescription()) msgs.push('rule description is empty (missing locale key?)');
  if (!(ctx.rule.examples && ctx.rule.examples.length > 0)) msgs.push('rule has no examples (rule.examples is empty)');
  for (const ex of ctx.rule.examples || []) {
    const got = ctx.rule.apply(ex.before, ex.options);
    if (got !== ex.after) msgs.push(`rule example ${L.J(ex.description)} does not hold: expected ${L.J(ex.after).slice(0, 150)} got ${L.J(got).slice(0, 150)}`);
  }
  const RB = ctx.src('rules/rule-builder');
  const builder = RB.RuleBuilderBase.getBuilderByName(ctx.rule.alias);
  if (!builder) msgs.push('no rule builder is registered under the rule alias');
  else {
    const keys = Object.getOwnPropertyNames(new builder.OptionsClass());
    const ctl = new Set(builder.optionBuilders.map((b) => b.optionsKey));
    for (const k of keys) {
      const has = RB.RuleBuilderBase.hasSettingControl(builder.OptionsClass.name, k);
      if (has && !ctl.has(k)) msgs.push(`option "${k}" has no setting control (add an option builder, or mark it @RuleBuilder.noSettingControl())`);
    }
    for (const o of ctx.rule.options) if (!o.getName()) msgs.push('an option of the rule has an empty name (missing locale key?)');
  }
  return msgs;
};
