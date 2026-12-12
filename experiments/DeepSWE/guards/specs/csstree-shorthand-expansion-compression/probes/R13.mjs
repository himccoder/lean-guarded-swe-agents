import { load, call, checkObj, finish, fails, n } from './lib.mjs';
const m = await load();
const forks = [
    ['fork({})', m.fork({})],
    ['fork({properties:{foo:"bar"}})', m.fork({ properties: { foo: 'bar' } })],
    ['fork({types:{custom:"foo"}})', m.fork({ types: { custom: 'foo' } })]
];
for (const [label, s] of forks) {
    const lx = s.lexer;
    const r = call(lx, 'expandShorthand', 'margin', '1px 2px 3px');
    checkObj(`${label}.lexer.expandShorthand('margin', '1px 2px 3px')`, r, { 'margin-top': '1px', 'margin-right': '2px', 'margin-bottom': '3px', 'margin-left': '2px' }, true);
    checkObj(`${label}.lexer.expandShorthand('overflow', 'hidden scroll')`, call(lx, 'expandShorthand', 'overflow', 'hidden scroll'), { 'overflow-x': 'hidden', 'overflow-y': 'scroll' }, true);
    checkObj(`${label}.lexer.expandShorthand('margin', 'inherit')`, call(lx, 'expandShorthand', 'margin', 'inherit'), { 'margin-top': 'inherit', 'margin-right': 'inherit', 'margin-bottom': 'inherit', 'margin-left': 'inherit' }, true);
    const c = call(lx, 'compressShorthand', 'margin', { 'margin-top': '1px', 'margin-right': '2px', 'margin-bottom': '3px', 'margin-left': '2px' });
    if (typeof c !== 'string' || n(c) !== '1px 2px 3px') fails.push(`${label}.lexer.compressShorthand('margin', ...) expected "1px 2px 3px", observed ${JSON.stringify(c)}`);
    const nl = call(lx, 'expandShorthand', 'foo', '1px');
    if (nl !== null) fails.push(`${label}.lexer.expandShorthand('foo', '1px') expected null (not a recognized shorthand), observed ${JSON.stringify(nl)}`);
    const nl2 = call(lx, 'expandShorthand', 'margin', 'red');
    if (nl2 !== null) fails.push(`${label}.lexer.expandShorthand('margin', 'red') expected null, observed ${JSON.stringify(nl2)}`);
}
// the default lexer keeps working after forks were created
checkObj("lexer.expandShorthand('gap', '1px 2px') after fork", call(m.lexer, 'expandShorthand', 'gap', '1px 2px'), { 'row-gap': '1px', 'column-gap': '2px' }, true);
finish();
