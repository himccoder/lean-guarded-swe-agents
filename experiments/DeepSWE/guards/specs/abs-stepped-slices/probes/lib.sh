#!/bin/bash
# Shared helpers for the abs-stepped-slices probes.
# Usage in a probe:  source /guard/probes/lib.sh ; need_build ; t 'code' 'expected stdout' ; ... ; finish
ABS="$GUARD_SHARED/abs"
FAILS=()
NCASE=0

need_build() {
  # Build failures are reported by R0 only; every other probe has "no information" when the tree does not build.
  if [ "$(cat "$GUARD_SHARED/build.status" 2>/dev/null)" != "ok" ]; then
    echo "cannot evaluate: the working tree does not build (see R0)"
    exit 2
  fi
}

# run_abs <code> : runs the program, sets OUT (stdout+stderr) and RC
run_abs() {
  NCASE=$((NCASE+1))
  local f="$GUARD_TMP/case$NCASE.abs"
  printf '%s\n' "$1" > "$f"
  OUT="$(cd "$GUARD_TMP" && timeout 20 "$ABS" "$f" 2>&1)"
  RC=$?
}

# t <code> <expected-stdout> : the program must exit 0 and print exactly the expected text
t() {
  run_abs "$1"
  if [ "$RC" -ne 0 ] || [ "$OUT" != "$2" ]; then
    local o="${OUT//$'\n'/ | }"
    FAILS+=("program: ${1//$'\n'/ ; }  expected output: ${2//$'\n'/ | }  observed (exit $RC): ${o:0:200}")
  fi
}

# te <code> <message> : the program must fail (non-zero exit) and its output must contain the message,
# with the message starting the error (i.e. at the start of the output or right after the "&{" wrapper)
te() {
  run_abs "$1"
  local first="${OUT#&\{}"
  if [ "$RC" -eq 0 ] || [[ "$first" != "$2"* ]]; then
    local o="${OUT//$'\n'/ | }"
    FAILS+=("program: ${1//$'\n'/ ; }  expected error starting with: $2  observed (exit $RC): ${o:0:200}")
  fi
}

finish() {
  if [ "${#FAILS[@]}" -eq 0 ]; then exit 0; fi
  echo "${#FAILS[@]} of $NCASE cases violated; first ones:"
  local i=0
  for f in "${FAILS[@]}"; do
    echo "- $f"
    i=$((i+1)); [ $i -ge 4 ] && break
  done
  exit 1
}
