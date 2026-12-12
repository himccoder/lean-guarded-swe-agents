import { pathToFileURL } from 'url';

export const fails = [];
export const THREW = Symbol('threw');

export async function load(onFail = 2) {
    try {
        return await import(pathToFileURL(process.cwd() + '/lib/index.js').href);
    } catch (e) {
        console.log('cannot import css-tree from /app/lib/index.js: ' + String(e && e.message).split('\n')[0]);
        process.exit(onFail);
    }
}

// normalise a value string: lowercase, collapse whitespace, no space around commas
export function n(s) {
    if (typeof s !== 'string') return s;
    return s.trim().toLowerCase().replace(/\s+/g, ' ').replace(/\s*,\s*/g, ',');
}

export function need(lx, name) {
    if (!lx || typeof lx[name] !== 'function') {
        console.log(`lexer.${name} is not a function (cannot evaluate)`);
        process.exit(2);
    }
}

const q = (v) => JSON.stringify(v);

export function call(lx, name, ...args) {
    need(lx, name);
    try {
        return lx[name](...args);
    } catch (e) {
        fails.push(`${name}(${args.map(q).join(', ')}) threw ${String(e && e.message).split('\n')[0]}`);
        return THREW;
    }
}

// check that result object has the wanted keys with wanted values (normalised)
export function checkObj(label, got, want, exact = false) {
    if (got === THREW) return;
    if (got === null || typeof got !== 'object') {
        fails.push(`${label}: expected an object, got ${q(got)}`);
        return;
    }
    for (const [k, v] of Object.entries(want)) {
        if (!Object.prototype.hasOwnProperty.call(got, k)) {
            fails.push(`${label}: missing longhand "${k}" (keys: ${Object.keys(got).join(', ')})`);
        } else if (v !== undefined && n(got[k]) !== n(v)) {
            fails.push(`${label}: ${k} expected ${q(v)}, observed ${q(got[k])}`);
        }
    }
    if (exact) {
        const extra = Object.keys(got).filter((k) => !(k in want));
        if (extra.length) fails.push(`${label}: unexpected extra keys: ${extra.join(', ')}`);
    }
}

export function checkAny(label, got, wants) {
    if (got === THREW) return;
    if (!wants.map(n).includes(n(got))) {
        fails.push(`${label}: expected one of ${q(wants)}, observed ${q(got)}`);
    }
}

export function finish() {
    if (fails.length) {
        console.log(fails.slice(0, 5).join('\n') + (fails.length > 5 ? `\n(+${fails.length - 5} more violations)` : ''));
        process.exit(1);
    }
    process.exit(0);
}

export const LONG = {
    margin: ['margin-top', 'margin-right', 'margin-bottom', 'margin-left'],
    padding: ['padding-top', 'padding-right', 'padding-bottom', 'padding-left'],
    inset: ['top', 'right', 'bottom', 'left'],
    'border-radius': ['border-top-left-radius', 'border-top-right-radius', 'border-bottom-right-radius', 'border-bottom-left-radius'],
    overflow: ['overflow-x', 'overflow-y'],
    gap: ['row-gap', 'column-gap'],
    'text-decoration': ['text-decoration-line', 'text-decoration-style', 'text-decoration-color', 'text-decoration-thickness'],
    background: ['background-image', 'background-position', 'background-size', 'background-repeat', 'background-origin', 'background-clip', 'background-attachment', 'background-color'],
    font: ['font-style', 'font-variant', 'font-weight', 'font-stretch', 'font-size', 'line-height', 'font-family'],
    'flex-flow': ['flex-direction', 'flex-wrap'],
    flex: ['flex-grow', 'flex-shrink', 'flex-basis'],
    border: ['border-width', 'border-style', 'border-color'],
    outline: ['outline-color', 'outline-style', 'outline-width'],
    'list-style': ['list-style-type', 'list-style-position', 'list-style-image']
};
for (const side of ['top', 'right', 'bottom', 'left']) {
    LONG['border-' + side] = [`border-${side}-width`, `border-${side}-style`, `border-${side}-color`];
}
export const ALL = Object.keys(LONG);
export const KEYWORDS = ['inherit', 'initial', 'unset', 'revert', 'revert-layer'];
