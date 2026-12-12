import { load, call, finish, fails } from './lib.mjs';
const { lexer } = await load();
const cases = [
    ['foo', '1px'], ['color', 'red'], ['margin-top', '1px'], ['border-top-width', '1px'], ['not-a-property', 'inherit'],
    ['margin', '1px 2px 3px 4px 5px'], ['margin', 'red'], ['margin', 'inherit 1px'], ['padding', '1px solid'],
    ['inset', 'foo'], ['border-radius', '1px 2px 3px 4px 5px'],
    ['overflow', '1px'], ['overflow', 'hidden scroll auto'], ['gap', 'red'], ['gap', '1px 2px 3px'],
    ['border-top', 'solid solid'], ['border-left', '1px 2px'], ['outline', 'foo'],
    ['text-decoration', 'underline underline'], ['flex-flow', 'row column'], ['flex-flow', 'nowrap wrap'],
    ['font', 'bold'], ['font', 'foo'], ['border', 'solid dashed'], ['background', 'foo bar'], ['flex', 'red']
];
for (const [p, v] of cases) {
    const r = call(lexer, 'expandShorthand', p, v);
    if (r !== null && !fails.some((f) => f.includes(`"${p}"`))) {
        fails.push(`expandShorthand('${p}', '${v}') expected null (${/^(foo|color|margin-top|border-top-width|not-a-property)$/.test(p) ? 'not a recognized shorthand' : 'value does not match the syntax'}), observed ${JSON.stringify(r)}`);
    }
}
finish();
