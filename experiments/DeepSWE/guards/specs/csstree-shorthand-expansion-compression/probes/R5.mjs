import { load, call, checkObj, checkAny, finish, LONG, n } from './lib.mjs';
const { lexer } = await load();
const [im, po, sz, rp, og, cl, at, co] = LONG.background;
const ex = (v) => call(lexer, 'expandShorthand', 'background', v);
const chk = (l, r, w) => checkObj(l, r, Object.fromEntries(LONG.background.map((k) => [k, w[k]])), true);
const lab = (v) => `expandShorthand('background', '${v}')`;
let v, r;
v = 'red'; chk(lab(v), r = ex(v), { [im]: 'none', [po]: undefined, [sz]: 'auto', [rp]: 'repeat', [og]: 'padding-box', [cl]: 'border-box', [at]: 'scroll', [co]: 'red' });
v = 'url(a.png) no-repeat fixed'; chk(lab(v), ex(v), { [im]: 'url(a.png)', [po]: undefined, [sz]: 'auto', [rp]: 'no-repeat', [og]: 'padding-box', [cl]: 'border-box', [at]: 'fixed', [co]: 'transparent' });
v = 'fixed no-repeat url(a.png)'; chk(lab(v), ex(v), { [im]: 'url(a.png)', [po]: undefined, [sz]: 'auto', [rp]: 'no-repeat', [og]: 'padding-box', [cl]: 'border-box', [at]: 'fixed', [co]: 'transparent' });
v = 'url(a.png) 10px 20px / 30px 40px repeat-x'; chk(lab(v), ex(v), { [im]: 'url(a.png)', [po]: '10px 20px', [sz]: '30px 40px', [rp]: 'repeat-x', [co]: 'transparent' });
// layers
v = 'url(a.png) no-repeat, url(b.png) 5px 6px / 7px 8px repeat-x red';
r = ex(v);
chk(lab(v), r, { [im]: 'url(a.png), url(b.png)', [rp]: 'no-repeat, repeat-x', [sz]: 'auto, 7px 8px' });
if (r && typeof r === 'object' && r[po] !== undefined) {
    const parts = n(r[po]).split(',');
    if (parts.length !== 2 || parts[1] !== '5px 6px') console.log(`${lab(v)}: background-position expected a 2-layer list ending in "5px 6px", observed ${JSON.stringify(r[po])}`), process.exit(1);
}
checkAny(`${lab(v)} background-color`, r && r[co], ['red', 'transparent, red']);
v = 'url(a.png), url(b.png) repeat-x';
r = ex(v);
chk(lab(v), r, { [im]: 'url(a.png), url(b.png)', [rp]: 'repeat, repeat-x', [at]: 'scroll, scroll', [co]: 'transparent' });
v = 'url(a.png) fixed, url(b.png), url(c.png) repeat-y blue';
chk(lab(v), ex(v), { [im]: 'url(a.png), url(b.png), url(c.png)', [at]: 'fixed, scroll, scroll', [rp]: 'repeat, repeat, repeat-y' });
finish();
