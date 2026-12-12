// Shared helpers for the probes (loaded by the probe test file; no vitest imports, uses globals).
import * as maybeNs from 'true-myth/maybe';
import * as resultNs from 'true-myth/result';
import * as taskNs from 'true-myth/task';
import * as toolbeltNs from 'true-myth/toolbelt';

export const maybe: any = maybeNs;
export const result: any = resultNs;
export const task: any = taskNs;
export const toolbelt: any = toolbeltNs;
export const Maybe: any = (maybeNs as any).default;
export const Result: any = (resultNs as any).default;
export const Task: any = (taskNs as any).default;

export function noinfo(msg: string): never {
  throw new Error('NOINFO: ' + msg);
}

/** Get a function from a module namespace; a missing entry point means "no information" for non-R0 probes. */
export function need(ns: any, nsName: string, name: string): any {
  const f = ns[name];
  if (typeof f !== 'function') noinfo(`${nsName}.${name} is not exported as a function`);
  return f;
}

export const just = (v: any) => Maybe.just(v);
export const nothing = () => Maybe.nothing();
export const ok = (v: any) => Result.ok(v);
export const err = (e: any) => Result.err(e);

export function isJustWith(m: any, v: any): boolean {
  return !!m && m.isJust === true && JSON.stringify(m.value) === JSON.stringify(v);
}
export function isOkWith(r: any, v: any): boolean {
  return !!r && r.isOk === true && JSON.stringify(r.value) === JSON.stringify(v);
}
export function isErrWith(r: any, e: any): boolean {
  return !!r && r.isErr === true && JSON.stringify(r.error) === JSON.stringify(e);
}
export function show(x: any): string {
  try {
    if (x && typeof x === 'object' && 'isJust' in x) return x.isJust ? `Just(${JSON.stringify(x.value)})` : 'Nothing';
    if (x && typeof x === 'object' && 'isOk' in x) return x.isOk ? `Ok(${JSON.stringify(x.value)})` : `Err(${JSON.stringify(x.error)})`;
    return JSON.stringify(x);
  } catch {
    return String(x);
  }
}

/** Generator that records how many items have been pulled from it. */
export function counting<T>(items: T[]) {
  const state = { pulled: 0 };
  const iterable: Iterable<T> = {
    [Symbol.iterator]() {
      let i = 0;
      return {
        next() {
          if (i < items.length) {
            state.pulled++;
            return { done: false, value: items[i++] as T };
          }
          return { done: true, value: undefined };
        },
      };
    },
  };
  return { iterable, state };
}

/** Await a task and return the Result. */
export async function settle(t: any): Promise<any> {
  return await t;
}
