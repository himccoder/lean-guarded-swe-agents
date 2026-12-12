#!/bin/bash
# Runs the repo's existing mocha suites (every package except @ark/attest, like the root `pnpm test`),
# with attest type assertions skipped, one package at a time so a load failure in one package does not
# hide the others. Writes "<file>::<full test title>" for every passing test to $1.
out="${1:?usage: regression.sh <out_file>}"
: > "$out" || exit 2
cd /app || exit 2
tmp="${GUARD_TMP:-$(mktemp -d)}"
ran=0
for pkg in json-schema schema type util regex fast-check repo; do
	[ -d "ark/$pkg/__tests__" ] || continue
	json="$tmp/mocha-$pkg.json"
	rm -f "$json"
	# --no-package: ignore the root package.json mocha config (its "spec" would be merged with ours);
	# the remaining options mirror that config.
	ATTEST_skipTypes=true timeout 600 ./node_modules/.bin/mocha --no-package \
		--node-option conditions=ark-ts --node-option import=tsx \
		--require ./ark/repo/mocha.globalSetup.ts --timeout 10000 \
		--ignore "**/node_modules/**/*" --reporter json \
		--reporter-option "output=$json" "ark/$pkg/__tests__/**/*.test.*" \
		>"$tmp/mocha-$pkg.log" 2>&1
	if [ -s "$json" ]; then
		node -e '
const fs = require("fs"), path = require("path")
const r = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
const ids = new Set((r.passes || []).map(t => path.relative("/app", t.file || "") + "::" + t.fullTitle))
for (const id of ids) console.log(id)
' "$json" >>"$out" && ran=1
		echo "$pkg: $(node -e 'const r=require(process.argv[1]); console.log(JSON.stringify(r.stats && {tests: r.stats.tests, passes: r.stats.passes, failures: r.stats.failures}))' "$json")"
	else
		echo "$pkg: no mocha JSON output"; tail -5 "$tmp/mocha-$pkg.log"
	fi
done
[ "$ran" = 1 ] || exit 2
exit 0
