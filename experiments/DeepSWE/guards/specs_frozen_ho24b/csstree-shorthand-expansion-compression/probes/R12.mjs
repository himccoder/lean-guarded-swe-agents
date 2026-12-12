import { load, call, finish, ALL, n, fails, THREW } from './lib.mjs';
const { lexer } = await load();
const values = {
    margin: ['1px', '1px 2px', '1px 2px 3px', '1px 2px 3px 4px', '1px 2px 2px', 'inherit'],
    padding: ['5px 10px', '1px 2px 3px 2px', 'unset'],
    inset: ['0', '1px 2px 3px', '1px 2px 3px 4px'],
    'border-radius': ['4px', '1px 2px 3px 4px', '1px 2px'],
    overflow: ['hidden', 'hidden scroll', 'auto'],
    gap: ['1px', '1px 2px'],
    'border-top': ['1px solid red', 'solid', '2px red'],
    'border-right': ['solid'], 'border-bottom': ['dashed blue'], 'border-left': ['1px solid red'],
    border: ['1px solid red', 'solid', 'red 2px'],
    outline: ['dotted 2px red', 'solid'],
    'list-style': ['square', 'inside url(a.png) square', 'url(a.png) inside'],
    'text-decoration': ['underline', 'underline dotted red 2px', 'wavy'],
    'flex-flow': ['row', 'column wrap', 'wrap-reverse'],
    flex: ['2 3 10px', '0 0 auto'],
    font: ['12px Arial', 'italic bold condensed 12px/1.5 Arial', 'small-caps bold 16px/20px Arial, sans-serif'],
    background: ['red', 'url(a.png) no-repeat fixed', 'url(a.png) 10px 20px / 30px 40px repeat-x red', 'padding-box url(a.png)']
};
for (const p of ALL) {
    for (const v of values[p] || []) {
        const e = call(lexer, 'expandShorthand', p, v);
        if (e === THREW) continue;
        if (!e || typeof e !== 'object') { console.log(`cannot build round-trip scenario: expandShorthand('${p}', '${v}') returned ${JSON.stringify(e)}`); process.exit(2); }
        const c = call(lexer, 'compressShorthand', p, e);
        if (typeof c !== 'string') { fails.push(`compressShorthand('${p}', expandShorthand('${p}', '${v}')) expected a shorthand string, observed ${JSON.stringify(c)}`); continue; }
        const e2 = call(lexer, 'expandShorthand', p, c);
        if (e2 === THREW) continue;
        const same = e2 && typeof e2 === 'object' && Object.keys(e).length === Object.keys(e2).length && Object.keys(e).every((k) => k in e2 && n(e[k]) === n(e2[k]));
        if (!same) fails.push(`round trip of ${p}: "${v}" -> compress -> "${c}" -> expand differs from expand("${v}"): ${JSON.stringify(e)} vs ${JSON.stringify(e2)}`);
    }
}
finish();
