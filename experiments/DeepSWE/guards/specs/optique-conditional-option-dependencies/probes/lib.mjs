// Shared helpers for probes. Imports the freshly built core package.
import { pathToFileURL } from "node:url";
const D = process.env.GUARD_SHARED + "/dist/";
const imp = (f) => import(pathToFileURL(D + f).href);

export function out(code, ...lines) {
  for (const l of lines) console.log(l);
  process.exit(code);
}
export const violated = (...l) => out(1, ...l);
export const noinfo = (...l) => out(2, ...l);

let M;
export async function load() {
  if (M) return M;
  try {
    const [prim, cons, mod, par, msg, vp] = await Promise.all([
      imp("primitives.js"), imp("constructs.js"), imp("modifiers.js"),
      imp("parser.js"), imp("message.js"), imp("valueparser.js"),
    ]);
    M = { ...prim, ...cons, ...mod, ...par, formatMessage: msg.formatMessage, ...vp };
  } catch (e) {
    noinfo("cannot load built core package from $GUARD_SHARED/dist: " + e.message);
  }
  return M;
}

// A value parser for "true"/"false" (custom, so probes do not depend on a bool() helper).
export function boolParser() {
  return {
    $mode: "sync",
    metavar: "BOOL",
    parse(s) {
      if (s === "true") return { success: true, value: true };
      if (s === "false") return { success: true, value: false };
      return { success: false, error: [{ type: "text", text: "bad bool" }] };
    },
    format(v) { return String(v); },
  };
}

// Parse and normalize: {ok, value, err}. Thrown errors count as failures with their message.
export function run(M, parser, args) {
  try {
    const r = M.parse(parser, args);
    if (r.success) return { ok: true, value: r.value, err: "" };
    let err;
    try { err = M.formatMessage(r.error); } catch { err = JSON.stringify(r.error); }
    return { ok: false, err, args };
  } catch (e) {
    return { ok: false, thrown: true, err: String(e && e.message || e), args };
  }
}
export const show = (a) => "[" + a.map((x) => JSON.stringify(x)).join(" ") + "]";

// Scenario checks. Each returns a violation string or null.
export function expectOk(label, M, parser, args, expectedValue) {
  const r = run(M, parser, args);
  if (!r.ok) return `${label}: parse(${show(args)}) should succeed but failed: ${r.err}`;
  if (expectedValue !== undefined) {
    for (const k of Object.keys(expectedValue)) {
      if (JSON.stringify(r.value[k]) !== JSON.stringify(expectedValue[k])) {
        return `${label}: parse(${show(args)}) gave ${k}=${JSON.stringify(r.value[k])}, expected ${JSON.stringify(expectedValue[k])}`;
      }
    }
  }
  return null;
}
export function expectRequiresErr(label, M, parser, args, mustContain = []) {
  const r = run(M, parser, args);
  if (r.ok) return `${label}: parse(${show(args)}) should fail with a "requires option" error but succeeded (value ${JSON.stringify(r.value)})`;
  if (!r.err.includes("requires option")) return `${label}: parse(${show(args)}) failed but the error lacks the literal "requires option": ${r.err}`;
  for (const s of mustContain) {
    if (!r.err.includes(s)) return `${label}: parse(${show(args)}) error should mention ${JSON.stringify(s)}: ${r.err}`;
  }
  return null;
}
export function helpEntryNames(M, parser, args) {
  const page = M.getDocPage(parser, args);
  const names = [];
  for (const sec of page?.sections ?? []) {
    for (const e of sec.entries) {
      const t = e.term;
      if (t && t.type === "option") names.push(...t.names);
    }
  }
  return names;
}
export function suggestTexts(M, parser, args) {
  const s = M.suggest(parser, args);
  return s.map((x) => x.text ?? x.pattern ?? "").filter((x) => x);
}
export function finish(problems) {
  const p = problems.filter(Boolean);
  if (p.length) violated(...p.slice(0, 4));
  out(0);
}
// Precondition: scenario without the feature must build and parse. Exit 2 otherwise.
export function precondition(M, parser, args, what) {
  const r = run(M, parser, args);
  if (!r.ok) noinfo(`precondition failed (${what}): parse(${show(args)}) failed: ${r.err}`);
}
