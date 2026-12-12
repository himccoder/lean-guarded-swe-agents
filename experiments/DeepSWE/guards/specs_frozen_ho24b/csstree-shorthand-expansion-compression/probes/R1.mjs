import { load, call, checkObj, finish, LONG } from './lib.mjs';
const { lexer } = await load();
for (const p of ['margin', 'padding', 'inset', 'border-radius']) {
    const [t, r, b, l] = LONG[p];
    const cases = [
        ['1px', [1, 1, 1, 1]],
        ['1px 2px', [1, 2, 1, 2]],
        ['1px 2px 3px', [1, 2, 3, 2]],
        ['1px 2px 3px 4px', [1, 2, 3, 4]]
    ];
    for (const [v, a] of cases) {
        const want = { [t]: a[0] + 'px', [r]: a[1] + 'px', [b]: a[2] + 'px', [l]: a[3] + 'px' };
        checkObj(`expandShorthand('${p}', '${v}')`, call(lexer, 'expandShorthand', p, v), want, true);
    }
}
finish();
