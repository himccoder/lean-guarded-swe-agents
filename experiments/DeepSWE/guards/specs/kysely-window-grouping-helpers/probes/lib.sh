# Usage (from a probe):  source /guard/probes/lib.sh; run_js R1.js
PROBE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${GUARD_TMP:=$(mktemp -d)}"
ensure_bundle() {
  if [ -n "${GUARD_SHARED:-}" ] && [ -s "$GUARD_SHARED/kysely.cjs" ]; then
    KYSELY_BUNDLE="$GUARD_SHARED/kysely.cjs"; return 0
  fi
  KYSELY_BUNDLE="$GUARD_TMP/kysely.cjs"
  if ! /app/node_modules/.bin/esbuild /app/src/index.ts --bundle --platform=node \
      --format=cjs --outfile="$KYSELY_BUNDLE" --log-level=error >"$GUARD_TMP/esbuild.log" 2>&1; then
    echo "could not evaluate: esbuild failed to bundle src/index.ts:"; head -n 3 "$GUARD_TMP/esbuild.log"; exit 2
  fi
}
run_js() {
  ensure_bundle
  export KYSELY_BUNDLE
  node "$PROBE_DIR/$1"
  exit $?
}
