# helpers: run_anko <script-text> -> sets OUT (stdout+stderr) and RC
ANKO="$GUARD_SHARED/anko"
[ -x "$ANKO" ] || { echo "anko binary not built (setup failed)"; exit 2; }
N=0
run_anko() {
  N=$((N+1)); local f="$GUARD_TMP/s$N.ank"
  printf '%s\n' "$1" > "$f"
  OUT=$(cd /app && timeout 60 "$ANKO" "$f" 2>&1); RC=$?
}
# expect_out <script> <expected stdout (exact)> <label>
expect_out() {
  run_anko "$1"
  if [ "$RC" -ne 0 ] || [ "$OUT" != "$2" ]; then
    echo "$3: script: $(printf '%s' "$1" | tr '\n' ';')"
    echo "expected output: $(printf '%s' "$2" | tr '\n' '|') (exit 0)"
    echo "observed (exit $RC): $(printf '%s' "$OUT" | head -3 | tr '\n' '|')"
    exit 1
  fi
}
# expect_parse_error <script> <label>
expect_parse_error() {
  run_anko "$1"
  if [ "$RC" -eq 0 ] || ! printf '%s' "$OUT" | grep -q 'invalid default argument declaration' || printf '%s' "$OUT" | grep -q 'SHOULDNOTRUN'; then
    echo "$2: script: $(printf '%s' "$1" | tr '\n' ';')"
    echo "expected non-zero exit with parse error 'invalid default argument declaration' before any execution"
    echo "observed (exit $RC): $(printf '%s' "$OUT" | head -3 | tr '\n' '|')"
    exit 1
  fi
}
# expect_run_error <script> <label>   (any runtime/parse failure, nonzero exit)
expect_error() {
  run_anko "$1"
  if [ "$RC" -eq 0 ]; then
    echo "$2: script: $(printf '%s' "$1" | tr '\n' ';')"
    echo "expected an error (non-zero exit) but it ran successfully with output: $(printf '%s' "$OUT" | head -3 | tr '\n' '|')"
    exit 1
  fi
}
