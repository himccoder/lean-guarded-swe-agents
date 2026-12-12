#!/bin/bash
# Run the repo's vitest suite; write "file::full test name" for each passing test.
out="$1"
cd /app
rm -f "$GUARD_TMP/vitest.json"
npx vitest run --reporter=json --outputFile="$GUARD_TMP/vitest.json" > "$GUARD_TMP/vitest.log" 2>&1
[ -s "$GUARD_TMP/vitest.json" ] || { tail -5 "$GUARD_TMP/vitest.log"; exit 2; }
node -e '
const r = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
const ids = [];
for (const f of r.testResults) for (const t of f.assertionResults)
  if (t.status === "passed") ids.push(f.name.replace(/^.*\/src\//, "src/") + "::" + t.fullName);
require("fs").writeFileSync(process.argv[2], ids.join("\n") + "\n");
' "$GUARD_TMP/vitest.json" "$out" || exit 2
exit 0
