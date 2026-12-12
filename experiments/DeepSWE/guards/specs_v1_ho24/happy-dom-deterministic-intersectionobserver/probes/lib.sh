# usage: source /guard/probes/lib.sh; run_ts R2
run_ts() {
  local id="$1" dir=/app/packages/happy-dom
  [ -d "$dir/test" ] || { echo "cannot find $dir/test"; exit 2; }
  local tf="$dir/test/zz_guard_${id}.test.ts" hf="$dir/test/zz_guard_h.ts"
  trap 'rm -f "$tf" "$hf"' EXIT
  cp "/guard/probes/${id}.test.ts" "$tf"
  cp /guard/probes/h.ts "$hf"
  export GUARD_OUT="$GUARD_TMP/${id}"
  rm -f "$GUARD_OUT.fail" "$GUARD_OUT.done"
  (cd "$dir" && timeout 240 npx vitest run "test/zz_guard_${id}.test.ts" > "$GUARD_TMP/${id}.vitest.log" 2>&1)
  if [ ! -f "$GUARD_OUT.done" ]; then
    echo "probe could not run (vitest output follows)"; tail -5 "$GUARD_TMP/${id}.vitest.log"; exit 2
  fi
  if [ -s "$GUARD_OUT.fail" ]; then head -5 "$GUARD_OUT.fail"; exit 1; fi
  exit 0
}
