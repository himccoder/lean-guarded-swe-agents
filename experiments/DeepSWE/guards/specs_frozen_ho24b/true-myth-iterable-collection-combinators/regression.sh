#!/bin/bash
# Existing vitest unit tests (test/*.test.ts, not integration); coverage and typecheck disabled for speed.
out="$1"
cd /app
rm -f /tmp/guard_reg.json
timeout 850 node_modules/.bin/vitest run --coverage.enabled=false --typecheck.enabled=false --reporter=json --outputFile=/tmp/guard_reg.json >/tmp/guard_reg.log 2>&1
if [ ! -s /tmp/guard_reg.json ]; then echo "vitest produced no report"; tail -20 /tmp/guard_reg.log; exit 2; fi
node -e '
const r = JSON.parse(require("fs").readFileSync("/tmp/guard_reg.json","utf8"));
const ids = [];
for (const f of r.testResults) {
  const file = f.name.replace(/^\/app\//, "");
  for (const t of f.assertionResults) if (t.status === "passed") ids.push(file + "::" + (t.fullName || t.title));
}
require("fs").writeFileSync(process.argv[1], ids.join("\n") + "\n");
console.log("passed tests:", ids.length);
' "$out"
exit 0
