#!/bin/bash
# Existing vitest suites of @clack/core and @clack/prompts (whole packages; they are fast). Writes "<pkg>::<file>::<test>" per passing test.
OUT=$1
T=${GUARD_TMP:-/tmp/guard_reg}
mkdir -p "$T"
: > "$OUT"
ran=0
for pkg in core prompts; do
	cd /app/packages/$pkg || exit 2
	BIN=/app/packages/prompts/node_modules/.bin/vitest
	[ -x "$BIN" ] || BIN=./node_modules/.bin/vitest
	[ -x "$BIN" ] || { echo "vitest not found"; exit 2; }
	rm -f "$T/$pkg.json"
	timeout 420 "$BIN" run --reporter=json --outputFile="$T/$pkg.json" --cache=false >"$T/$pkg.log" 2>&1
	if [ -s "$T/$pkg.json" ]; then
		ran=1
		node -e '
const j=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));
const out=[];
for(const f of j.testResults) for(const a of f.assertionResults) if(a.status==="passed") out.push(process.argv[2]+"::"+f.name.replace(/^.*\/packages\/[^/]+\//,"")+"::"+a.fullName);
require("fs").appendFileSync(process.argv[3],out.join("\n")+"\n");
' "$T/$pkg.json" "$pkg" "$OUT"
	fi
done
[ $ran = 1 ] || exit 2
exit 0
