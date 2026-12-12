import { load, call, finish, LONG, n, fails } from './lib.mjs';
const { lexer } = await load();
const co = (p, vals, want) => {
    const names = LONG[p];
    const obj = {};
    const order = names.map((_, i) => i).reverse();
    for (const i of order) obj[names[i]] = vals[i];
    const r = call(lexer, 'compressShorthand', p, obj);
    const norm = typeof r === 'string' ? r.trim().toLowerCase().replace(/\s+/g, ' ') : r;
    if (norm !== want) fails.push(`compressShorthand('${p}', ${names.map((k, i) => k + ':' + vals[i]).join(', ')}) expected "${want}", observed ${JSON.stringify(r)}`);
};
co('text-decoration', ['underline', 'dotted', 'red', '2px'], 'underline dotted red 2px');
co('text-decoration', ['none', 'solid', 'currentcolor', 'auto'], 'none solid currentcolor auto');
co('font', ['italic', 'normal', 'bold', 'normal', '12px', '1.5', 'Arial'], 'italic normal bold normal 12px/1.5 arial');
co('font', ['normal', 'small-caps', '700', 'condensed', '16px', '20px', 'Arial, sans-serif'], 'normal small-caps 700 condensed 16px/20px arial, sans-serif');
co('background', ['url(a.png)', '10px 20px', '30px 40px', 'no-repeat', 'padding-box', 'border-box', 'fixed', 'red'], 'url(a.png) 10px 20px/30px 40px no-repeat padding-box border-box fixed red');
co('background', ['none', '0% 0%', 'auto', 'repeat', 'padding-box', 'border-box', 'scroll', 'transparent'], 'none 0% 0%/auto repeat padding-box border-box scroll transparent');
// implied: other shorthands follow the CSS syntax order
co('flex-flow', ['column', 'wrap'], 'column wrap');
co('flex', ['2', '3', '10px'], '2 3 10px');
co('border-top', ['1px', 'solid', 'red'], '1px solid red');
co('border-left', ['3px', 'dashed', 'blue'], '3px dashed blue');
co('border', ['1px', 'solid', 'red'], '1px solid red');
finish();
