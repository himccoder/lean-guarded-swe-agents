#!/bin/bash
# Runs the existing core test-suite (packages/core/tests) and writes the IDs of passing tests to $1.
out="$1"
cd /app/packages/core || exit 2
tmp="${GUARD_TMP:-/tmp}/regr"; mkdir -p "$tmp"
VT=./node_modules/.bin/vitest
[ -x "$VT" ] || VT=/app/node_modules/.bin/vitest
[ -x "$VT" ] || exit 2
timeout 800 "$VT" run --reporter=json --outputFile="$tmp/vt.json" >"$tmp/vt.log" 2>&1
[ -s "$tmp/vt.json" ] || { tail -5 "$tmp/vt.log"; exit 2; }
node -e '
const r = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
const ids = [];
for (const f of r.testResults) {
  const file = f.name.replace(/^.*\/packages\/core\//, "");
  for (const t of f.assertionResults) if (t.status === "passed") ids.push(file + "::" + t.fullName);
}
require("fs").writeFileSync(process.argv[2], ids.join("\n") + "\n");
console.log(ids.length + " passing");
' "$tmp/vt.json" "$out" || exit 2
exit 0
