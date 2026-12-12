import { load, call, finish, ALL, LONG, KEYWORDS, n, fails } from './lib.mjs';
const { lexer } = await load();
for (const p of ALL) {
    for (const k of KEYWORDS) {
        const r = call(lexer, 'expandShorthand', p, k);
        if (r && typeof r === 'object') {
            const keys = Object.keys(r);
            const missing = LONG[p].filter((x) => !keys.includes(x));
            if (missing.length) fails.push(`expandShorthand('${p}', '${k}') is missing longhands: ${missing.join(', ')}`);
            for (const key of keys) if (n(r[key]) !== k) fails.push(`expandShorthand('${p}', '${k}'): ${key} expected "${k}", observed ${JSON.stringify(r[key])}`);
        } else if (r !== undefined && !fails.length) {
            fails.push(`expandShorthand('${p}', '${k}') expected an object with every longhand set to "${k}", observed ${JSON.stringify(r)}`);
        }
    }
}
// 'unset' etc. in uppercase/lowercase mix is not probed (case handling not pinned)
finish();
