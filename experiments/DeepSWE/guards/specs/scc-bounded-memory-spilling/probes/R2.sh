#!/bin/bash
# R2: with --bounded-memory, a missing --bounded-memory-dir, a missing --bounded-memory-max-in-memory-files, or a
# max <= 0 is rejected with a non-zero exit (with and without --bounded-memory-stats).
. "$(dirname "$0")/lib.sh"
mkfixture fx
run_scc ok --bounded-memory --bounded-memory-dir "$T/sp" --bounded-memory-max-in-memory-files 3 --format-multi json:stdout fx
[ "$(rc_of ok)" = 0 ] || bounded_fail ok "valid run: scc --bounded-memory --bounded-memory-dir D --bounded-memory-max-in-memory-files 3 --format-multi json:stdout fx"
rej() {  # rej WHAT ARGS...
  local what=$1; shift
  run_scc r "$@" --format-multi json:stdout,csv:stdout fx
  local rc; rc=$(rc_of r)
  if [ "$rc" = 0 ] || [ "$rc" = 124 ]; then
    report "scc $* --format-multi json:stdout,csv:stdout fx ($what): expected an error exit, got exit $rc"
  fi
}
for extra in "" "--bounded-memory-stats"; do
  rej "no --bounded-memory-dir"                     --bounded-memory --bounded-memory-max-in-memory-files 3 $extra
  rej "no --bounded-memory-max-in-memory-files"     --bounded-memory --bounded-memory-dir "$T/sp2" $extra
done
rej "max must be > 0" --bounded-memory --bounded-memory-dir "$T/sp" --bounded-memory-max-in-memory-files 0
rej "max must be > 0" --bounded-memory --bounded-memory-dir "$T/sp" --bounded-memory-max-in-memory-files=-1 --bounded-memory-stats
finish
