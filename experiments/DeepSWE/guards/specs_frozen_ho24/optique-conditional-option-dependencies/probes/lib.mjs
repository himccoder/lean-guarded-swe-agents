// Shared helpers for guard probes. Imports the repo sources directly.
const SRC = "/app/packages/core/src/";
export const P = await import(SRC + "primitives.ts");
export const C = await import(SRC + "constructs.ts");
export const M = await import(SRC + "modifiers.ts");
export const V = await import(SRC + "valueparser.ts");
export const PA = await import(SRC + "parser.ts");
export const MSG = await import(SRC + "message.ts");
export const { object } = C;
export const { optional, withDefault } = M;
export const { option } = P;
export const { string } = V;

// a value parser producing booleans from "true"/"false"
export const bool = {
  $mode: "sync",
  metavar: "BOOL",
  parse(s) {
    if (s === "true") return { success: true, value: true };
    if (s === "false") return { success: true, value: false };
    return { success: false, error: MSG.message`bad bool ${s}` };
  },
  format(v) { return String(v); },
};

const fails = [];
export function fail(msg) { fails.push(msg); }
export function show(v) { return JSON.stringify(v); }

export function errText(e) {
  try { return MSG.formatMessage(e); } catch { return String(e); }
}

// Returns {ok, value, error(text), threw(bool)}.
export function run(parser, args) {
  try {
    const r = PA.parseSync(parser, args);
    if (r.success) return { ok: true, value: r.value };
    return { ok: false, error: errText(r.error) };
  } catch (e) {
    if (e instanceof TypeError || e instanceof ReferenceError) {
      return { ok: false, crashed: true, error: `${e.name}: ${e.message}` };
    }
    let t;
    try { t = e?.message ?? String(e); } catch { t = String(e); }
    if (e && typeof e === "object" && "error" in e && typeof e.message !== "string") {
      t = errText(e.error);
    }
    return { ok: false, threw: true, error: String(t) };
  }
}
export function helpNames(parser, args = []) {
  const page = PA.getDocPageSync(parser, args);
  const names = [];
  for (const s of page?.sections ?? []) {
    for (const e of s.entries ?? []) {
      if (e.term?.type === "option") names.push(...e.term.names);
    }
  }
  return names;
}
export function suggestTexts(parser, args) {
  return PA.suggestSync(parser, args).map((s) => s.text ?? s.pattern ?? "");
}
// expectation helpers; label describes the invocation
export function expectOk(label, parser, args, check) {
  const r = run(parser, args);
  if (!r.ok) fail(`${label}: expected parse success, got error: ${r.error}`);
  else if (check) { const m = check(r.value); if (m) fail(`${label}: ${m}`); }
}
export function expectFail(label, parser, args, substrs = []) {
  const r = run(parser, args);
  if (r.ok) { fail(`${label}: expected a validation error, but parsing succeeded with ${show(r.value)}`); return; }
  if (r.crashed) { fail(`${label}: expected a validation error, but got an internal crash: ${r.error}`); return; }
  for (const s of substrs) {
    if (!r.error.includes(s)) fail(`${label}: error should include ${show(s)}, got: ${show(r.error)}`);
  }
}
export function finish() {
  if (fails.length === 0) process.exit(0);
  for (const f of fails.slice(0, 5)) console.log(f);
  process.exit(1);
}
export async function main(fn) {
  try { await fn(); } catch (e) {
    console.log("probe error: " + (e?.stack ?? e)); process.exit(2);
  }
  finish();
}
