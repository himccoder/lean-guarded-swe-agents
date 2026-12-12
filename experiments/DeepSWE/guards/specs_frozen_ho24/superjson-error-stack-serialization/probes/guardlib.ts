import SuperJSON from './index.js';

export { SuperJSON };
export const mk = (errorStack?: any, extra: any = {}) =>
  new SuperJSON(errorStack === undefined ? extra : { ...extra, errorStack });

export function mkErr(
  message: string,
  stack: string,
  name?: string,
  Ctor: any = Error,
  opts?: any
) {
  const e: any = opts ? new Ctor(message, opts) : new Ctor(message);
  if (name) e.name = name;
  e.stack = stack;
  return e;
}

export function fail(msg: string): never {
  throw new Error(msg);
}

export function eq(actual: any, expected: any, what: string) {
  const a = JSON.stringify(actual);
  const b = JSON.stringify(expected);
  if (a !== b) fail(`${what}: expected ${b} but got ${a}`);
}

/** annotation of a root value, e.g. 'Error/stack' */
export function rootAnn(res: any): any {
  const v = res.meta?.values;
  return Array.isArray(v) ? v[0] : undefined;
}

export const lines = (...l: string[]) => l.join('\n');
