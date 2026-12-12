// existing lexer API still works and expand/compress do not mutate their inputs or the lexer
import { load, need, finish, fails, n } from './lib.mjs';
const m = await load();
const lx = m.lexer;
const has = typeof lx.expandShorthand === 'function' && typeof lx.compressShorthand === 'function';
const before = JSON.stringify(Object.keys(lx.properties).sort());
const dumpBefore = lx.toString();
const obj = { 'margin-top': '1px', 'margin-right': '2px', 'margin-bottom': '1px', 'margin-left': '2px' };
const objCopy = JSON.stringify(obj);
if (has) {
try { lx.compressShorthand('margin', obj); lx.expandShorthand('margin', '1px 2px'); lx.expandShorthand('background', 'url(a.png) red'); lx.expandShorthand('font', '12px Arial'); } catch (err) { console.log('cannot build scenario: ' + err.message); process.exit(2); }
}
if (has && JSON.stringify(obj) !== objCopy) fails.push(`compressShorthand mutated its input object: ${JSON.stringify(obj)}`);
if (has && (JSON.stringify(Object.keys(lx.properties).sort()) !== before || lx.toString() !== dumpBefore)) fails.push('expandShorthand/compressShorthand changed the lexer state (properties/types)');
// pre-existing API
const ok = lx.matchProperty('margin', m.parse('1px 2px', { context: 'value' }));
if (!ok || ok.error) fails.push(`pre-existing lexer.matchProperty('margin', '1px 2px') now fails: ${ok && ok.error && ok.error.message}`);
const bad = lx.matchProperty('margin', m.parse('red', { context: 'value' }));
if (!bad || !bad.error) fails.push("pre-existing lexer.matchProperty('margin', 'red') no longer reports an error");
if (!lx.getProperty('margin') || !lx.getProperty('overflow')) fails.push('pre-existing lexer.getProperty() no longer returns shorthand properties');
const s = m.fork({ properties: { foo: 'bar' } });
if (s.lexer.checkPropertyName('foo')) fails.push("pre-existing fork({properties}) custom property 'foo' is no longer recognized");
if (lx.properties.margin === undefined) fails.push('lexer.properties lost margin');
finish();
