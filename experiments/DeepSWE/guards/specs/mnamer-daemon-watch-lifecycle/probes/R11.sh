#!/bin/bash
# --validate-daemon-config accepts valid configs with exit 0
. /guard/probes/lib.sh
good() {
  i=$((i+1)); printf '%s' "$1" > "$W/good$i.json"
  mn --validate-daemon-config --daemon-config "$W/good$i.json"
  [ "$LASTRC" = 0 ] || fail "--validate-daemon-config on a VALID config ($2): $1" "expected exit 0, observed $LASTRC" "output: $LASTOUT"
}
i=0
good '{"watch":[]}' "empty watch array is valid"
good '{"watch":[{"path":"/does/not/exist","movie_directory":"/also/missing"}]}' "minimal entry (non-existent dirs are skipped at run time, not invalid)"
good '{"watch":[{"path":"/a","movie_directory":"/b","exclude":["*.tmp","*.partial"]},{"path":"/c","movie_directory":"/d","exclude":[]},{"path":"/e","movie_directory":"/f"}]}' "multiple entries with and without exclude"
# --batch and other new flags must parse alongside it
mn --validate-daemon-config --daemon-config "$W/good1.json" --batch --daemon-state "$W/s.json" --lines 3
[ "$LASTRC" = 0 ] || fail "--validate-daemon-config with --batch --daemon-state --lines should still exit 0 on a valid config; observed $LASTRC: $LASTOUT"
exit 0
