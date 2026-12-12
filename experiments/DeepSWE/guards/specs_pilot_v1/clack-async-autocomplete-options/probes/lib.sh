#!/usr/bin/env bash
# Shared helpers for the clack-async-autocomplete-options probes. Source it; cwd must be the repo root (/app).
PROBES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$(pwd)"
BASE_COMMIT=8a96e2dcd7f821d1250b58cf71c327679f94de25
GUARD_CLEAN=()
trap 'rm -rf "${GUARD_CLEAN[@]}" 2>/dev/null' EXIT

# vitest config: core needs nothing special; prompts mirrors packages/prompts/vitest.config.ts and aliases
# '@clack/core' to the core *source*, so no build output is needed or written.
vt_config() { # $1 pkg, $2 dir -> prints config path
	local cfg="$2/zz_guard_vitest_$1.config.mjs"
	if [ "$1" = prompts ]; then
		cat >"$cfg" <<EOF
export default {
  cache: false,
  resolve: { alias: [{ find: /^@clack\/core\$/, replacement: '$APP/packages/core/src/index.ts' }] },
  test: { env: { FORCE_COLOR: '1' }, snapshotSerializers: ['vitest-ansi-serializer'], testTimeout: 60000 },
};
EOF
	else
		cat >"$cfg" <<EOF
export default { cache: false, test: { testTimeout: 60000 } };
EOF
	fi
	echo "$cfg"
}

# vt_run <pkg> <in-repo test path relative to packages/pkg> <json out> [extra vitest args...]
# The test file must already be in place. Returns vitest's exit code (124 on timeout).
vt_run() {
	local pkg=$1 rel=$2 out=$3
	shift 3
	local tmp="${GUARD_TMP:-${GUARD_SHARED:-/tmp}}"
	local cfgdir
	cfgdir=$(mktemp -d "$tmp/vtcfg.XXXXXX")
	local cfg
	cfg=$(vt_config "$pkg" "$cfgdir")
	(cd "$APP/packages/$pkg" && timeout "${VT_TIMEOUT:-240}" ./node_modules/.bin/vitest run "$rel" \
		--root "$APP/packages/$pkg" --config "$cfg" --reporter=json --outputFile="$out" "$@") >"$out.log" 2>&1
}

# vt_probe <core|prompts> <ID>: report the probe tests "<ID>: ..." of probes/<pkg>.probe.ts.
# Uses the results precomputed by probes/setup.sh when present, otherwise runs just this ID.
vt_probe() {
	local pkg=$1 id=$2
	local shared="${GUARD_SHARED:-}/$pkg.json"
	if [ -n "${GUARD_SHARED:-}" ] && [ -s "$shared" ] && grep -q "\"$id: " "$shared"; then
		node "$PROBES_DIR/report.mjs" "$shared" "$id"
		exit $?
	fi
	local dest="test/zz_guard_${id}_probe.test.ts"
	GUARD_CLEAN+=("$APP/packages/$pkg/$dest")
	cp "$PROBES_DIR/$pkg.probe.ts" "$APP/packages/$pkg/$dest" || { echo "cannot place probe test file"; exit 2; }
	local out="$GUARD_TMP/$pkg-$id.json"
	vt_run "$pkg" "$dest" "$out" -t "^$id: "
	local rc=$?
	rm -f "$APP/packages/$pkg/$dest"
	if [ $rc -eq 124 ]; then
		echo "$id: probe tests timed out (hang?) after ${VT_TIMEOUT:-240}s"
		exit 2
	fi
	if [ ! -s "$out" ]; then
		echo "$id: vitest produced no report (rc=$rc): $(tail -3 "$out.log" | tr '\n' ' ' | cut -c1-300)"
		exit 2
	fi
	node "$PROBES_DIR/report.mjs" "$out" "$id"
	exit $?
}
