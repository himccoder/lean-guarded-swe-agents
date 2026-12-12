# helpers for probes. Source after setting nothing; uses $GUARD_SHARED and $GUARD_TMP.
[ -x "$GUARD_SHARED/driver" ] || { echo "probe driver missing (setup failed)"; exit 2; }
SCR=(); OUT=()
# run MODE script1 [script2 ...]: runs scripts in order in ONE environment; OUT[i] is the result line of script i
#   result line: "OK|<go type>|<value>"  or  "ERR|<message>"
run() {
  local mode=$1; shift
  SCR=("$@"); local files=() i=0 s
  for s in "$@"; do i=$((i+1)); printf '%s\n' "$s" > "$GUARD_TMP/s$i.ank"; files+=("$GUARD_TMP/s$i.ank"); done
  RAW=$(timeout 60 "$GUARD_SHARED/driver" "$mode" "${files[@]}" 2>&1); RC=$?
  OUT=(); while IFS= read -r l; do OUT+=("$l"); done <<<"$RAW"
  if [ "$mode" = typedopt ] && [ "${OUT[0]:-}" = "NOFIELD" ]; then run plain "${SCR[@]}"; return; fi
  if [ "$mode" = typed ] && [ "${OUT[0]:-}" = "NOFIELD" ]; then
    echo "vm.Options has no TypedBindings field (expected vm.Options{TypedBindings: true})"; exit 1
  fi
  case "${OUT[0]:-}" in DRIVERERR*) echo "driver error: $RAW"; exit 2;; esac
  if [ $RC -ne 0 ] || [ ${#OUT[@]} -ne ${#SCR[@]} ]; then
    echo "script run crashed or timed out (rc=$RC) running: ${SCR[*]} -- output: $(echo "$RAW" | head -3)"; exit 1
  fi
}
fail() { echo "$*"; exit 1; }
# ok I [EXACT]: script I must succeed (and, if EXACT is given, produce exactly "OK|type|value")
ok() {
  local i=$1 want=${2:-}
  case "${OUT[$i]}" in OK\|*) ;; *) fail "script \`${SCR[$i]}\` should succeed but returned: ${OUT[$i]#ERR|}";; esac
  [ -z "$want" ] || [ "${OUT[$i]}" = "OK|$want" ] || fail "script \`${SCR[$i]}\` expected result (type|value) $want but got ${OUT[$i]#OK|}"
}
# err I TOKEN...: script I must fail with a message containing every TOKEN
err() {
  local i=$1; shift; local t
  case "${OUT[$i]}" in ERR\|*) ;; *) fail "script \`${SCR[$i]}\` should have failed with an error but returned ${OUT[$i]#OK|}";; esac
  for t in "$@"; do
    case "${OUT[$i]}" in *"$t"*) ;; *) fail "script \`${SCR[$i]}\`: error message must contain '$t' but was: ${OUT[$i]#ERR|}";; esac
  done
}
