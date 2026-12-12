#!/bin/bash
# R12: bounded mode honors a csv-stream file destination: csv-stream:<file> writes exactly the bytes that
# csv-stream:stdout prints (same flags and inputs) into <file>.
. /guard/probes/lib.sh; need_scc
flat fd a desc; sorted_files fd
W=(--file-process-job-workers 1 --sort name)
run u "${W[@]}" --format-multi "csv-stream:stdout" "${FILES[@]}"; ref_ok u "csv-stream:stdout"
for m in 1 3; do
  bounded b$m "$T/spill$m" $m "${W[@]}" --format-multi "csv-stream:$T/out$m.csv" "${FILES[@]}"
  expect_ok b$m "bounded max=$m --format-multi csv-stream:<file>"
  if [ ! -f "$T/out$m.csv" ]; then
    echo "bounded max=$m --format-multi csv-stream:$T/out$m.csv exited 0 but did not create the file (csv-stream file destination not honored)"; exit 1
  fi
  same_bytes "$T/u.out" "$T/out$m.csv" "csv-stream:<file> content vs unbounded csv-stream:stdout bytes (max=$m)"
done
exit 0
