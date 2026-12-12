import { load, call, checkObj, finish, LONG } from './lib.mjs';
const { lexer } = await load();
// two-value shorthands
for (const [p, [x, y]] of [['overflow', LONG.overflow], ['gap', LONG.gap]]) {
    const one = p === 'overflow' ? 'hidden' : '1px';
    const two = p === 'overflow' ? ['hidden', 'scroll'] : ['1px', '2px'];
    checkObj(`expandShorthand('${p}', '${one}')`, call(lexer, 'expandShorthand', p, one), { [x]: one, [y]: one }, true);
    checkObj(`expandShorthand('${p}', '${two.join(' ')}')`, call(lexer, 'expandShorthand', p, two.join(' ')), { [x]: two[0], [y]: two[1] }, true);
}
finish();
