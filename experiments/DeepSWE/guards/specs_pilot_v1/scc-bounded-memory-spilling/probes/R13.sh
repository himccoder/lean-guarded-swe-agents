#!/bin/bash
# R13 (ambiguous, recommended reading): with a csv-stream file destination in bounded mode the csv-stream rows go
# to the file instead of stdout: stdout carries no csv-stream header line.
. /guard/probes/lib.sh; need_scc
flat fd a desc
bounded b "$T/spill" 2 --format-multi "csv-stream:$T/o.csv,json:stdout" fd
expect_ok b "bounded max=2 --format-multi csv-stream:<file>,json:stdout"
if grep -qxF "$CSVS_HEADER" "$T/b.out"; then
  echo "bounded --format-multi csv-stream:<file>,json:stdout still printed the csv-stream output ('$CSVS_HEADER' ...) on stdout; expected it to go only to <file>"; exit 1
fi
if [ ! -s "$T/o.csv" ]; then
  echo "bounded --format-multi csv-stream:<file>,json:stdout did not write the csv-stream output into <file>"; exit 1
fi
exit 0
