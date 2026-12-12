#!/bin/bash
# R16: a spill directory inside the scanned path is excluded from counting: bounded output equals the unbounded
# output for the same tree without the spill dir (relative and absolute spill dir paths, nested, scanning "."
# implicitly, a second run that finds the first run's leftover spill files, a pre-existing source file in it).
. "$(dirname "$0")/lib.sh"
mkfixture fx
MULTI=csv:stdout   # with --by-file: one row per counted file, sorted by file name (deterministic)
# references: the plain tree, scanned as "fx" from $T and implicitly as "." from inside fx
run_scc "$T/ref" --by-file --format-multi $MULTI fx
(cd fx && run_scc "$T/refdot" --by-file --format-multi $MULTI)
{ [ "$(rc_of "$T/ref")" = 0 ] && [ "$(rc_of "$T/refdot")" = 0 ]; } || { echo "cannot evaluate: unbounded reference run failed"; exit 2; }
chk() {  # chk CWD REF DIR LABEL ARGS...  (DIR is given to --bounded-memory-dir as is)
  local cwd=$1 ref=$2 d=$3 label=$4; shift 4
  bm "$d" 1
  local what="(cwd $cwd) scc --bounded-memory --bounded-memory-dir $d --bounded-memory-max-in-memory-files 1 --by-file --format-multi $MULTI $*"
  (cd "$cwd" && run_scc "$T/b" "${BM[@]}" --by-file --format-multi $MULTI "$@")
  [ "$(rc_of "$T/b")" = 0 ] || bounded_fail "$T/b" "$what"
  if ! cmp -s "$ref.out" "$T/b.out"; then
    local extra; extra=$(diff "$ref.out" "$T/b.out" | grep '^> ' | head -1 | cut -c3-120)
    report "$what [$label]: output differs from the run over the same tree without the spill dir: $(first_diff "$ref.out" "$T/b.out")${extra:+; first unexpected line: $extra}; the spill dir inside the scanned path must be excluded from counting"
  fi
}
chk "$T" "$T/ref" fx/spill_rel "relative, created by the run" fx
chk "$T" "$T/ref" fx/spill_rel "relative, second run with leftover spill files" fx
rm -rf fx/spill_rel
mkdir -p fx/deep/spill_abs; printf 'package main\n\nfunc main() {\n\tprintln(1)\n}\n' > fx/deep/spill_abs/stale.go
chk "$T" "$T/ref" "$T/fx/deep/spill_abs" "absolute, nested, pre-existing with a .go file in it" fx
rm -rf fx/deep
chk "$T/fx" "$T/refdot" .scc-spill "scanning '.' implicitly, spill dir .scc-spill"
chk "$T/fx" "$T/refdot" .scc-spill "scanning '.' implicitly, second run"
rm -rf fx/.scc-spill
finish
