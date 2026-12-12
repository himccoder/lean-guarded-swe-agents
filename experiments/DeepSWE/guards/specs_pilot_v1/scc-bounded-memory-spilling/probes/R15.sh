#!/bin/bash
# R15: the combined --format-multi stdout (several stdout formats, csv-stream in the middle) is byte-identical to
# the unbounded run: same per-format content, same ordering and concatenation (in the current code the streamed
# csv-stream rows come before the buffered formats, each buffered format followed by "\n").
. /guard/probes/lib.sh; need_scc
flat fd a desc; sorted_files fd
W=(--file-process-job-workers 1 --sort name)
FM="json:stdout,csv-stream:stdout,csv:stdout,json2:stdout"
run u "${W[@]}" --format-multi "$FM" "${FILES[@]}"; ref_ok u "$FM"
for m in 1 3; do
  bounded b$m "$T/spill$m" $m "${W[@]}" --format-multi "$FM" "${FILES[@]}"
  expect_ok b$m "bounded max=$m --format-multi $FM"
  same_bytes "$T/u.out" "$T/b$m.out" "combined stdout of --format-multi $FM (max=$m)"
done
exit 0
