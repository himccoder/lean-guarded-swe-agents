import { load, n } from './lib.mjs';
const m = await load(1);
const lx = m.lexer;
const bad = [];
for (const [label, l] of [['lexer', lx], ['fork().lexer', m.fork({}).lexer]]) {
    for (const f of ['expandShorthand', 'compressShorthand']) {
        if (typeof l[f] !== 'function') bad.push(`${label}.${f} is not a function`);
    }
}
if (!bad.length) {
    try {
        const e = lx.expandShorthand('margin', '1px 2px');
        const want = { 'margin-top': '1px', 'margin-right': '2px', 'margin-bottom': '1px', 'margin-left': '2px' };
        if (!e || typeof e !== 'object') bad.push(`expandShorthand('margin', '1px 2px') returned ${JSON.stringify(e)}, expected {margin-top:'1px', margin-right:'2px', margin-bottom:'1px', margin-left:'2px'}`);
        else for (const [k, v] of Object.entries(want)) if (n(e[k]) !== v) bad.push(`expandShorthand('margin', '1px 2px')[${k}] expected ${v}, observed ${JSON.stringify(e[k])}`);
        const c = lx.compressShorthand('margin', want);
        if (n(c) !== '1px 2px') bad.push(`compressShorthand('margin', {top 1px, right 2px, bottom 1px, left 2px}) expected "1px 2px", observed ${JSON.stringify(c)}`);
    } catch (err) {
        bad.push('simplest use threw: ' + String(err && err.message).split('\n')[0]);
    }
}
if (bad.length) { console.log(bad.slice(0, 5).join('\n')); process.exit(1); }
process.exit(0);
