import { load, call, finish, LONG, n, fails } from './lib.mjs';
const { lexer } = await load();
const co = (p, vals, want) => {
    const names = LONG[p];
    const obj = {};
    // scrambled insertion order on purpose
    [3, 1, 0, 2].filter((i) => i < names.length).forEach((i) => { obj[names[i]] = vals[i]; });
    const r = call(lexer, 'compressShorthand', p, obj);
    if (typeof r !== 'string' || n(r) !== want) fails.push(`compressShorthand('${p}', ${names.map((k, i) => k + ':' + vals[i]).join(', ')}) expected "${want}", observed ${JSON.stringify(r)}`);
};
for (const p of ['margin', 'padding', 'inset', 'border-radius']) {
    co(p, ['1px', '1px', '1px', '1px'], '1px');
    co(p, ['1px', '2px', '1px', '2px'], '1px 2px');
    co(p, ['1px', '2px', '3px', '2px'], '1px 2px 3px');
    co(p, ['1px', '2px', '3px', '4px'], '1px 2px 3px 4px');
    co(p, ['1px', '2px', '2px', '2px'], '1px 2px 2px');
    co(p, ['1px', '1px', '2px', '1px'], '1px 1px 2px');
    co(p, ['1px', '2px', '2px', '1px'], '1px 2px 2px 1px');
    co(p, ['1px', '1px', '1px', '2px'], '1px 1px 1px 2px');
    co(p, ['1px', '2px', '1px', '3px'], '1px 2px 1px 3px');
}
const two = (p, a, b, want) => {
    const [x, y] = LONG[p];
    const r = call(lexer, 'compressShorthand', p, { [y]: b, [x]: a });
    if (typeof r !== 'string' || n(r) !== want) fails.push(`compressShorthand('${p}', {${x}: ${a}, ${y}: ${b}}) expected "${want}", observed ${JSON.stringify(r)}`);
};
two('overflow', 'hidden', 'hidden', 'hidden');
two('overflow', 'hidden', 'scroll', 'hidden scroll');
two('overflow', 'scroll', 'hidden', 'scroll hidden');
two('gap', '1px', '1px', '1px');
two('gap', '1px', '2px', '1px 2px');
two('gap', '2px', '1px', '2px 1px');
finish();
