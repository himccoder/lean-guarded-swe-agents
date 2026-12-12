#!/bin/bash
# R19: a spill directory inside the scanned path is not counted: json+csv summary output of bounded runs equals the
# unbounded output of the same tree without the spill directory, on a first run and on a second run (when the
# first run's spill files are still there).  Checked with absolute paths, and with scan path "." and spill dir
# "./spill" from inside the tree.
. /guard/probes/lib.sh; need_scc
mktree tr; mktree tr2
FM="json:stdout,csv:stdout"
run u --format-multi "$FM" tr; ref_ok u "$FM"
for r in 1 2; do
  bounded a$r "$T/tr/spill" 1 --format-multi "$FM" "$T/tr"
  expect_ok a$r "bounded max=1, spill dir inside the scanned directory (run $r)"
  same_bytes "$T/u.out" "$T/a$r.out" "spill dir <scan>/spill inside scanned path <scan> (absolute paths), run $r: counts must exclude the spill directory"
done
for r in 1 2; do
  RUN_CWD="$T/tr2" bounded c$r "./spill" 1 --format-multi "$FM" .
  expect_ok c$r "bounded max=1, cwd=tree, scan '.', --bounded-memory-dir ./spill (run $r)"
  same_bytes "$T/u.out" "$T/c$r.out" "scan '.' with --bounded-memory-dir ./spill, run $r: counts must exclude the spill directory"
done
exit 0
