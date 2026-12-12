#!/bin/bash
# R16 (ambiguous, recommended reading): in bounded mode, when --sort is given, csv-stream rows come out in that
# order: --sort name => ascending file name; --sort lines => descending Lines (scc's convention for numeric sort
# keys, as in csv --by-file).  Fixture: 20 files in one directory whose line counts increase with the name, scanned
# with the default (parallel) workers.
. /guard/probes/lib.sh; need_scc
flat fa b asc
check() {  # check FILE KEY -> prints a violation and returns 1 if rows are not in KEY order
  python3 -I - "$1" "$2" <<'PY'
import csv, sys
path, key = sys.argv[1], sys.argv[2]
rows = list(csv.reader(open(path, newline="")))
if not rows or rows[0][:3] != ["Language", "Provider", "Filename"]:
    print(f"csv-stream output has no csv-stream header; first line: {rows[0] if rows else '(empty)'}"); sys.exit(1)
data = [r for r in rows[1:] if r]
if len(data) != 20:
    print(f"expected 20 csv-stream rows, got {len(data)}"); sys.exit(1)
if key == "name":
    got = [r[2] for r in data]; want = sorted(got)
else:
    got = [int(r[3]) for r in data]; want = sorted(got, reverse=True)
if got != want:
    i = next(k for k in range(len(got)) if got[k] != want[k])
    col = "Filename ascending" if key == "name" else "Lines descending"
    print(f"--sort {key}: csv-stream rows not in {col} order; first mismatch at row {i+1}: got {got[i]!r}, expected {want[i]!r}; got order starts {got[:5]}")
    sys.exit(1)
PY
}
for key in lines name; do
  for m in 1 3; do
    bounded b$key$m "$T/spill$key$m" $m --sort $key --format-multi "csv-stream:stdout" fa
    expect_ok b$key$m "bounded max=$m --sort $key --format-multi csv-stream:stdout"
    msg=$(check "$T/b$key$m.out" $key) || { echo "bounded max=$m: $msg"; exit 1; }
  done
done
exit 0
