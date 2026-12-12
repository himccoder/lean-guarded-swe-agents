import { load, call, finish, LONG, KEYWORDS, ALL, n, fails } from './lib.mjs';
const { lexer } = await load();
const mk = (p, f) => Object.fromEntries(LONG[p].map((k, i) => [k, f(k, i)]));
for (const p of ALL) {
    for (const k of KEYWORDS) {
        const r = call(lexer, 'compressShorthand', p, mk(p, () => k));
        if (typeof r !== 'string' || n(r) !== k) fails.push(`compressShorthand('${p}', every longhand "${k}") expected "${k}", observed ${JSON.stringify(r)}`);
    }
    // different CSS-wide keywords -> null
    const r2 = call(lexer, 'compressShorthand', p, mk(p, (_, i) => (i === 0 ? 'initial' : 'inherit')));
    if (r2 !== null) fails.push(`compressShorthand('${p}', first longhand "initial", others "inherit") expected null, observed ${JSON.stringify(r2)}`);
    const r3 = call(lexer, 'compressShorthand', p, mk(p, (_, i) => (i === LONG[p].length - 1 ? 'unset' : 'revert')));
    if (r3 !== null) fails.push(`compressShorthand('${p}', last longhand "unset", others "revert") expected null, observed ${JSON.stringify(r3)}`);
    // incomplete longhand set -> null
    const full = mk(p, () => 'inherit');
    delete full[LONG[p][LONG[p].length - 1]];
    const r4 = call(lexer, 'compressShorthand', p, full);
    if (r4 !== null) fails.push(`compressShorthand('${p}', without ${LONG[p][LONG[p].length - 1]}) expected null (incomplete longhand set), observed ${JSON.stringify(r4)}`);
    const r5 = call(lexer, 'compressShorthand', p, {});
    if (r5 !== null) fails.push(`compressShorthand('${p}', {}) expected null (incomplete), observed ${JSON.stringify(r5)}`);
}
for (const [p, o] of [['foo', { foo: '1px' }], ['color', { color: 'red' }], ['margin-top', { 'margin-top': '1px' }], ['border-top-width', { 'border-top-width': '1px' }]]) {
    const r = call(lexer, 'compressShorthand', p, o);
    if (r !== null) fails.push(`compressShorthand('${p}', ...) expected null (not a recognized shorthand), observed ${JSON.stringify(r)}`);
}
// incomplete with concrete values
const r6 = call(lexer, 'compressShorthand', 'margin', { 'margin-top': '1px', 'margin-right': '1px', 'margin-bottom': '1px' });
if (r6 !== null) fails.push(`compressShorthand('margin', top/right/bottom only) expected null, observed ${JSON.stringify(r6)}`);
const r7 = call(lexer, 'compressShorthand', 'font', { 'font-style': 'normal', 'font-variant': 'normal', 'font-weight': 'normal', 'font-stretch': 'normal', 'font-size': '12px', 'line-height': 'normal' });
if (r7 !== null) fails.push(`compressShorthand('font', without font-family) expected null, observed ${JSON.stringify(r7)}`);
finish();
