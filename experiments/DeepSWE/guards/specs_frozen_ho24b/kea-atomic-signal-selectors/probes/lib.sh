# usage: source lib.sh; run_probe R2 [strict_missing_exit1]
run_probe() {
  local id="$1" strict="${2:-}"
  local dir=/app/test/jest
  cp /guard/probes/lib.js "$dir/zz_guard_lib.js"
  cp "/guard/probes/$id.js" "$dir/zz_guard_$id.js"
  trap "rm -f $dir/zz_guard_lib.js $dir/zz_guard_$id.js" EXIT
  rm -f "$GUARD_TMP/result.json"
  (cd /app && NODE_ENV=test BABEL_ENV=test timeout 250 node_modules/.bin/jest "test/jest/zz_guard_$id.js" --silent=false > "$GUARD_TMP/jest.log" 2>&1)
  if [ ! -f "$GUARD_TMP/result.json" ]; then
    if [ -n "$strict" ]; then
      echo "the probe could not run against this working tree (build/import failure):"
      grep -v '^\s*$' "$GUARD_TMP/jest.log" | head -8 | cut -c1-300
      exit 1
    fi
    echo "probe did not produce a result (jest failed to run); log tail:"; tail -5 "$GUARD_TMP/jest.log" | cut -c1-300
    exit 2
  fi
  node -e '
    const r=JSON.parse(require("fs").readFileSync(process.env.GUARD_TMP+"/result.json","utf8"));
    if(r.msg && r.code!==0) console.log(r.msg.split("\n").slice(0,5).join("\n"));
    process.exit(r.code)'
  exit $?
}
