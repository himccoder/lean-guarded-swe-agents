#!/bin/bash
# R11: csv-stream output of bounded --format-multi is byte-identical to unbounded.
# Deterministic setup: 20 files passed explicitly in name order, one processing worker (unbounded output order ==
# argument order == name order == decreasing lines), with and without --sort name.  A directory scan with default
# workers (non-deterministic order even unbounded) is compared as header + multiset of rows.
. /guard/probes/lib.sh; need_scc
flat fd a desc; sorted_files fd
W=(--file-process-job-workers 1)
i=0
for S in none name; do
  SO=(); [ "$S" = name ] && SO=(--sort name)
  i=$((i + 1))
  run u$i "${W[@]}" "${SO[@]}" --format-multi "csv-stream:stdout" "${FILES[@]}"; ref_ok u$i "csv-stream:stdout"
  for m in 1 3; do
    bounded b$i$m "$T/spill$i$m" $m "${W[@]}" "${SO[@]}" --format-multi "csv-stream:stdout" "${FILES[@]}"
    expect_ok b$i$m "bounded max=$m csv-stream:stdout"
    same_bytes "$T/u$i.out" "$T/b$i$m.out" "--format-multi csv-stream:stdout ${SO[*]} (20 files given in name order, --file-process-job-workers 1, --bounded-memory-max-in-memory-files $m)"
  done
done
# directory scan, default workers: same header line and same multiset of data rows
run ud --format-multi "csv-stream:stdout" fd; ref_ok ud "csv-stream:stdout dir"
bounded bd "$T/spilld" 2 --format-multi "csv-stream:stdout" fd
expect_ok bd "bounded max=2 csv-stream:stdout on a directory"
if [ "$(head -1 "$T/ud.out")" != "$(head -1 "$T/bd.out")" ]; then
  echo "csv-stream header differs: unbounded '$(head -1 "$T/ud.out")' vs bounded '$(head -1 "$T/bd.out")'"; exit 1
fi
tail -n +2 "$T/ud.out" | LC_ALL=C sort > "$T/ud.rows"; tail -n +2 "$T/bd.out" | LC_ALL=C sort > "$T/bd.rows"
if ! cmp -s "$T/ud.rows" "$T/bd.rows"; then
  echo "csv-stream rows differ (as a set) between unbounded and bounded (max=2) for a 20-file directory: $(diff "$T/ud.rows" "$T/bd.rows" | grep '^[<>]' | head -2 | tr '\n' ' ')"; exit 1
fi
exit 0
