#!/bin/bash
# Existing tests around HttpApi: platform (HttpApi*, OpenApi*) and platform-node (HttpApi, HttpServer, HttpClient).
OUT="$1"
: > "$OUT"
T="${GUARD_TMP:-/tmp}"
ran=0
run() { # <package dir> <test files...>
  local dir="$1"; shift
  local json="$T/reg_$(basename "$dir").json"
  rm -f "$json"
  (cd "/app/$dir" && timeout 500 npx vitest run "$@" --reporter=json --outputFile="$json" >"$T/reg_$(basename "$dir").log" 2>&1)
  if [ -s "$json" ]; then
    ran=1
    node -e '
const fs=require("fs");const r=JSON.parse(fs.readFileSync(process.argv[1],"utf8"));const pkg=process.argv[2];
for(const f of r.testResults){const file=f.name.replace(/^.*\/packages\//,"packages/");
 for(const t of f.assertionResults){ if(t.status==="passed") console.log(file+"::"+t.fullName) }}' "$json" "$dir" >> "$OUT"
  fi
}
run packages/platform test/HttpApiBuilder.test.ts test/HttpApiError.test.ts test/OpenApi.test.ts test/OpenApiJsonSchema.test.ts
run packages/platform-node test/HttpApi.test.ts test/HttpServer.test.ts test/HttpClient.test.ts
[ "$ran" = 1 ] || exit 2
exit 0
