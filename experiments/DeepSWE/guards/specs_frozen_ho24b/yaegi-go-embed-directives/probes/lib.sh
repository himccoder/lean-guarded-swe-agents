# shared helpers; source with: . /guard/probes/lib.sh
H="$GUARD_SHARED/harness"
need_harness() {
  if [ ! -x "$H" ]; then
    echo "guard harness could not be built (repo does not build?): $(head -c 500 "$GUARD_SHARED/build.log" 2>/dev/null | head -5)"
    exit 2
  fi
}
# newcase NAME -> creates $GUARD_TMP/NAME and sets C to it
newcase() { C="$GUARD_TMP/$1"; rm -rf "$C"; mkdir -p "$C"; }
# run_prog ROOT ENTRY : sets RC, OUT (stdout), ERR (stderr)
run_prog() {
  OUT=$(cd "$GUARD_TMP" && timeout 120 "$H" "$1" "$2" 2>"$GUARD_TMP/stderr.txt"); RC=$?
  ERR=$(head -c 600 "$GUARD_TMP/stderr.txt" | head -6)
  if [ $RC -eq 4 ] || [ $RC -eq 124 ] || [ $RC -gt 4 ]; then echo "harness problem rc=$RC: $ERR"; exit 2; fi
}
# expect_out LABEL EXPECTED : after run_prog; exit 1 on eval error or output mismatch
expect_out() {
  if [ $RC -ne 0 ] && echo "$ERR" | grep -q 'import "embed"'; then echo "$1: cannot evaluate, import \"embed\" fails (R0): $ERR"; exit 2; fi
  if [ $RC -ne 0 ]; then echo "$1: interpreter failed (expected success): $ERR"; exit 1; fi
  if [ "$OUT" != "$2" ]; then
    echo "$1: output differs."; echo "expected:"; echo "$2" | head -6; echo "observed:"; echo "$OUT" | head -6; exit 1
  fi
}
# expect_err LABEL : after run_prog; exit 1 unless the interpreter reported an error
expect_err() {
  if [ $RC -ne 3 ]; then echo "$1: expected an error from EvalPath, got none; output: $(echo "$OUT" | head -3)"; exit 1; fi
}
# w RELPATH < content : write a file under $C
w() { mkdir -p "$(dirname "$C/$1")"; cat > "$C/$1"; }
