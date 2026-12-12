# shared helpers; source from probes
BIN="$GUARD_SHARED/anko"
if [ ! -x "$BIN" ]; then
  echo "could not evaluate: anko CLI was not built (see build.log)"
  tail -5 "$GUARD_SHARED/build.log" 2>/dev/null
  exit 2
fi
# run_script "<anko source>" -> sets OUT (stdout+stderr) and RC
run_script() {
  printf '%s\n' "$1" > "$GUARD_TMP/s.ank"
  OUT=$(cd "$GUARD_TMP" && timeout 60 "$BIN" s.ank 2>&1)
  RC=$?
}
# unsupported: valid-looking declaration could not even be parsed -> cannot evaluate this requirement
bail_if_syntax() {
  if echo "$OUT" | grep -q "syntax error\|invalid default argument declaration\|unexpected"; then
    echo "could not evaluate: script was rejected at parse time (default-argument syntax unsupported?): $(echo "$OUT" | head -2)"
    exit 2
  fi
}
# expect "<expected text>" "<what was run>"
expect_out() {
  if [ "$OUT" != "$1" ]; then
    echo "ran: $2"
    echo "expected output:"
    echo "$1"
    echo "observed output (exit $RC):"
    echo "$OUT" | head -6
    exit 1
  fi
}
