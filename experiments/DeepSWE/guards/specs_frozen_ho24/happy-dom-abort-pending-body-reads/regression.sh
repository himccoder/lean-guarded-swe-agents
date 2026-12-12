#!/bin/bash
# usage: regression.sh <out_file>. Runs existing vitest suites around fetch bodies, browser shutdown and async tasks.
OUT="$1"
cd /app/packages/happy-dom || exit 2
J="${GUARD_TMP:-/tmp}/reg.json"
rm -f "$J"
timeout 1000 npx vitest run test/fetch test/browser test/async-task-manager test/window/BrowserWindow.test.ts test/window/DetachedWindowAPI.test.ts \
  --reporter=json --outputFile="$J" --testTimeout=5000 >/dev/null 2>&1
[ -s "$J" ] || exit 2
node -e '
const r = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
const out = [];
for (const f of r.testResults) {
  const file = f.name.replace(/^.*\/packages\/happy-dom\//, "");
  for (const t of f.assertionResults) if (t.status === "passed") out.push(file + "::" + t.fullName);
}
require("fs").writeFileSync(process.argv[2], out.join("\n") + "\n");
' "$J" "$OUT" || exit 2
exit 0
