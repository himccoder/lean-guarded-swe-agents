#!/bin/bash
# R14: tabular and wide in bounded mode: the aggregate "Total" rows equal the unbounded ones.
. /guard/probes/lib.sh; need_scc
mktree tr
run u --format-multi "tabular:stdout,wide:stdout" tr; ref_ok u "tabular:stdout,wide:stdout"
grep '^Total' "$T/u.out" > "$T/u.tot"
[ "$(wc -l < "$T/u.tot")" -eq 2 ] || { echo "could not evaluate: unbounded output has $(wc -l < "$T/u.tot") Total rows, expected 2"; exit 2; }
for m in 1 3; do
  bounded b$m "$T/spill$m" $m --format-multi "tabular:stdout,wide:stdout" tr
  expect_ok b$m "bounded max=$m --format-multi tabular:stdout,wide:stdout"
  grep '^Total' "$T/b$m.out" > "$T/b$m.tot"
  if ! cmp -s "$T/u.tot" "$T/b$m.tot"; then
    echo "tabular/wide Total rows differ with --bounded-memory-max-in-memory-files $m (30 files):"
    echo "  unbounded: $(tr -s ' ' < "$T/u.tot" | tr '\n' '|')"
    echo "  bounded:   $(tr -s ' ' < "$T/b$m.tot" | tr '\n' '|')"
    exit 1
  fi
done
exit 0
