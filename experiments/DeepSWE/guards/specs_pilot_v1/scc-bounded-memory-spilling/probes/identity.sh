#!/bin/bash
# identity.sh FORMAT [extra scc flags...]: FORMAT output (stdout destination and file destination) of a bounded
# --format-multi run (max=1 and max=3) is byte-identical to the unbounded --format-multi output (tree fixture).
. /guard/probes/lib.sh; need_scc
F=$1; shift
mktree tr
run u "$@" --format-multi "$F:stdout" tr; ref_ok u "--format-multi $F:stdout"
run uf "$@" --format-multi "$F:$T/u_file.out" tr; ref_ok uf "--format-multi $F:<file>"
for m in 1 3; do
  bounded b$m "$T/spill$m" $m "$@" --format-multi "$F:stdout" tr
  expect_ok b$m "bounded max=$m $* --format-multi $F:stdout"
  same_bytes "$T/u.out" "$T/b$m.out" "$* --format-multi $F:stdout with --bounded-memory-max-in-memory-files $m (30 files)"
  bounded bf$m "$T/spillf$m" $m "$@" --format-multi "$F:$T/b_file$m.out" tr
  expect_ok bf$m "bounded max=$m $* --format-multi $F:<file>"
  if [ ! -f "$T/b_file$m.out" ]; then echo "bounded max=$m --format-multi $F:<file> did not create the output file"; exit 1; fi
  same_bytes "$T/u_file.out" "$T/b_file$m.out" "$* --format-multi $F:<file> with --bounded-memory-max-in-memory-files $m (file content)"
done
exit 0
