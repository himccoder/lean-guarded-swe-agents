import { load, call, checkObj, finish, LONG } from './lib.mjs';
const { lexer } = await load();
const ex = (p, v, want, exact = false) => checkObj(`expandShorthand('${p}', '${v}')`, call(lexer, 'expandShorthand', p, v), want, exact);
const CC = 'currentcolor';
for (const s of ['top', 'right', 'bottom', 'left']) {
    const p = 'border-' + s, w = `${p}-width`, st = `${p}-style`, c = `${p}-color`;
    ex(p, 'solid', { [w]: 'medium', [st]: 'solid', [c]: CC }, true);
    ex(p, '2px red', { [w]: '2px', [st]: 'none', [c]: 'red' }, true);
    ex(p, 'red dashed 3px', { [w]: '3px', [st]: 'dashed', [c]: 'red' }, true);
    ex(p, '1px solid red', { [w]: '1px', [st]: 'solid', [c]: 'red' }, true);
}
// outline: any order; only given components asserted
ex('outline', 'dotted 2px red', { 'outline-color': 'red', 'outline-style': 'dotted', 'outline-width': '2px' }, true);
ex('outline', '2px red dotted', { 'outline-color': 'red', 'outline-style': 'dotted', 'outline-width': '2px' }, true);
ex('outline', 'red dotted 2px', { 'outline-color': 'red', 'outline-style': 'dotted', 'outline-width': '2px' }, true);
ex('outline', 'solid', { 'outline-style': 'solid', 'outline-width': 'medium', 'outline-color': undefined }, true);
// list-style
const [lt, lp, li] = LONG['list-style'];
ex('list-style', 'square', { [lt]: 'square', [lp]: 'outside', [li]: 'none' }, true);
ex('list-style', 'inside square', { [lt]: 'square', [lp]: 'inside', [li]: 'none' }, true);
ex('list-style', 'square inside', { [lt]: 'square', [lp]: 'inside', [li]: 'none' }, true);
ex('list-style', 'url(a.png) inside', { [lt]: 'disc', [lp]: 'inside', [li]: 'url(a.png)' }, true);
ex('list-style', 'inside url(a.png) square', { [lt]: 'square', [lp]: 'inside', [li]: 'url(a.png)' }, true);
// flex-flow
ex('flex-flow', 'row', { 'flex-direction': 'row', 'flex-wrap': 'nowrap' }, true);
ex('flex-flow', 'column', { 'flex-direction': 'column', 'flex-wrap': 'nowrap' }, true);
ex('flex-flow', 'wrap', { 'flex-direction': 'row', 'flex-wrap': 'wrap' }, true);
ex('flex-flow', 'wrap-reverse column', { 'flex-direction': 'column', 'flex-wrap': 'wrap-reverse' }, true);
ex('flex-flow', 'column wrap', { 'flex-direction': 'column', 'flex-wrap': 'wrap' }, true);
// border (one level: border-width / border-style / border-color, not the per-side longhands)
for (const [v, w, s, c] of [['1px solid red', '1px', 'solid', 'red'], ['red 1px solid', '1px', 'solid', 'red'], ['solid', 'medium', 'solid', CC], ['dashed blue', 'medium', 'dashed', 'blue']]) {
    const r = call(lexer, 'expandShorthand', 'border', v);
    checkObj(`expandShorthand('border', '${v}')`, r, { 'border-width': w, 'border-style': s, 'border-color': c });
    if (r && typeof r === 'object') {
        const deep = Object.keys(r).filter((k) => /^border-(top|right|bottom|left)-/.test(k));
        if (deep.length) fails_push(deep);
    }
}
function fails_push(deep) {
    console.log(`expandShorthand('border', ...) must expand one level only, but returned nested longhands: ${deep.join(', ')}`);
    process.exit(1);
}
// flex
ex('flex', '2 3 10px', { 'flex-grow': '2', 'flex-shrink': '3', 'flex-basis': '10px' }, true);
ex('flex', '0 0 auto', { 'flex-grow': '0', 'flex-shrink': '0', 'flex-basis': 'auto' }, true);
finish();
