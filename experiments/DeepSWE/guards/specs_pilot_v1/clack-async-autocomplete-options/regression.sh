#!/usr/bin/env bash
# Regression: the repo's whole existing vitest suites of @clack/core and @clack/prompts (~640 tests, ~30 s).
# prompts resolves '@clack/core' to packages/core/src via an alias (same settings as
# packages/prompts/vitest.config.ts), so no build output is needed or written into the repo.
# Writes "<path relative to /app>::<describe > ... > test>" for every passing test to $1.
set -u
OUT=${1:?usage: regression.sh <out_file>}
GUARD_TMP=${GUARD_TMP:-$(mktemp -d)}
mkdir -p "$GUARD_TMP"
source "$(dirname "$0")/probes/lib.sh"
: >"$OUT"
ran=0
for pkg in core prompts; do
	out="$GUARD_TMP/regression-$pkg.json"
	VT_TIMEOUT=500 vt_run "$pkg" test/ "$out" --exclude '**/zz_guard_*' --exclude '**/node_modules/**'
	rc=$?
	if [ ! -s "$out" ]; then
		echo "$pkg: vitest produced no report (rc=$rc)"
		tail -20 "$out.log"
		continue
	fi
	ran=1
	node -e '
const d = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
const app = process.argv[2];
for (const f of d.testResults) for (const a of f.assertionResults || [])
  if (a.status === "passed") console.log(f.name.replace(app + "/", "") + "::" + [...a.ancestorTitles, a.title].join(" > "));
' "$out" "$APP" >>"$OUT"
	echo "$pkg: rc=$rc, passing=$(grep -c "^packages/$pkg/" "$OUT")"
done
[ $ran -eq 1 ] || exit 2
exit 0
