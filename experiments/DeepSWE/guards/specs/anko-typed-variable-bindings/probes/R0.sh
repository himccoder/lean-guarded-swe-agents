#!/bin/bash
GUARD_R0=1; source /guard/probes/lib.sh
# Smoke: the option exists, the three syntax forms run, and one mismatch is rejected.
chk() { # mode script type value
  run "$1" "$2"
  if [ "$R" != "OK|$3|$4" ]; then echo "TypedBindings=$1, script: $2"; echo "expected $3 $4, observed: $R"; exit 1; fi
}
chk on 'var x: int64 = 10; x' int64 10
chk on 'var x: int64; x' int64 0
chk on 'var a, b: int64 = 1, 2; a + b' int64 3
run on 'var x: int64 = 10; x = "a"; x'
case "$R" in
  ERR\|*"type error"*) ;;
  *) echo "script: var x: int64 = 10; x = \"a\"  (TypedBindings=true)"; echo "expected an error containing 'type error'; observed: $R"; exit 1;;
esac
chk off 'var x: int64 = 10; x' int64 10
exit 0
