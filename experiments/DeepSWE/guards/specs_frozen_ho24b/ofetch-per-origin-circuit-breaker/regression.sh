#!/bin/bash
# Runs the repo's existing vitest suite (test/index.test.ts) and writes IDs of passing tests.
out="$1"
cd /app || exit 2
rep="${GUARD_TMP:-/tmp}/vitest.json"
rm -f "$rep"
timeout 800 npx vitest run --reporter=json --outputFile="$rep" >"${GUARD_TMP:-/tmp}/vitest.log" 2>&1
[ -s "$rep" ] || { tail -20 "${GUARD_TMP:-/tmp}/vitest.log"; exit 2; }
node -e '
const r = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
const ids = [];
for (const f of r.testResults) {
  const file = f.name.replace(/^.*?\/(test\/)/, "$1");
  for (const t of f.assertionResults) if (t.status === "passed") ids.push(file + "::" + t.fullName);
}
require("fs").writeFileSync(process.argv[2], ids.join("\n") + "\n");
console.log(ids.length + " passing tests");
' "$rep" "$out" || exit 2
exit 0
