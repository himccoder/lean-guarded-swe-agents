#!/bin/bash
# Shared helpers for the scc bounded-memory probes. Source it: . "$(dirname "$0")/lib.sh"
# Everything runs inside $GUARD_TMP; the repository is never touched.
set -u
PROBES=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SCC="${GUARD_SHARED:-/tmp/guard/shared}/scc"
PY="python3 -I $PROBES/check.py"
# One directory-walker worker and one file worker: with a flat fixture directory, files then reach the
# formatter in a fixed order (directory order), so even arrival-order-sensitive outputs are reproducible.
ONEW=(--file-process-job-workers 1 --directory-walker-job-workers 1)
NFILES=24

if [ ! -x "$SCC" ]; then
  echo "cannot evaluate: scc binary was not built by setup.sh (go build failed?):"
  tail -3 "${GUARD_SHARED:-/tmp/guard/shared}/build.log" 2>/dev/null
  exit 2
fi
T=${GUARD_TMP:?GUARD_TMP not set}
cd "$T" || exit 2

# mkfixture DIR: a flat directory with 24 source files in 6 languages. Every file has a distinct line count
# and a distinct code count (so sorting by lines or code has no ties), and some names contain a comma,
# a double quote, a space or non-ASCII characters.
mkfixture() {
  local d=$1 i j ext name cp L C R M B X
  local exts=(go py js c rs sh)
  mkdir -p "$d"
  for i in $(seq 1 $NFILES); do
    ext=${exts[$(( (i - 1) % 6 ))]}
    case $i in
      3) name="name,with,commas" ;;
      8) name='quote"d' ;;
      13) name="space name" ;;
      17) name="ünïcödé" ;;
      *) name=$(printf 'f%02d_%s' "$i" "$ext") ;;
    esac
    case $ext in py|sh) cp="#" ;; *) cp="//" ;; esac
    L=$((30 + i)); C=$(( (i * 7) % 24 + 3 )); R=$((L - C)); M=$((R / 2 + i % 2)); B=$((R - M))
    X=$(( (i * 5) % 11 )); [ "$X" -gt "$C" ] && X=$C
    {
      for j in $(seq 1 $M); do echo "$cp comment $j of file $i"; done
      for j in $(seq 1 $B); do echo ""; done
      for j in $(seq 1 $C); do
        if [ "$j" -le "$X" ]; then echo "if a$j == $j then b$j"; else echo "v$j = $j + $i"; fi
      done
    } > "$d/$name.$ext"
  done
}

# run_scc PREFIX ARGS...: run scc (60 s limit), stdout -> PREFIX.out, stderr -> PREFIX.err, exit code -> PREFIX.rc
run_scc() {
  local p=$1; shift
  timeout 60 "$SCC" "$@" > "$p.out" 2> "$p.err"
  echo $? > "$p.rc"
}
rc_of() { cat "$1.rc"; }

# bounded_fail PREFIX WHAT: print why a bounded run failed and exit 1 (an unknown flag = missing interface).
bounded_fail() {
  local p=$1 what=$2 rc
  rc=$(cat "$p.rc")
  if grep -qi "unknown flag: --bounded-memory" "$p.err" "$p.out" 2>/dev/null; then
    echo "$what: scc rejected the flag ($(grep -hi -m1 'unknown flag' "$p.err" "$p.out" | head -1)); the --bounded-memory* CLI flags are missing"
  elif [ "$rc" = 124 ]; then
    echo "$what: did not finish within 60 s (hang/deadlock in bounded mode?)"
  else
    echo "$what: exited $rc (expected 0); stderr: $(head -c 300 "$p.err" | tr '\n' ' ')"
  fi
  exit 1
}

# first_diff A B: describe the first differing byte of two files
first_diff() {
  local r
  r=$(cmp "$1" "$2" 2>&1 | head -1)
  echo "${r:-files differ in length} (sizes $(wc -c < "$1") vs $(wc -c < "$2") bytes)"
}

# run_golden PREFIX RESDIR: run every golden_cmds.txt line whose ID starts with PREFIX (cwd $T, fixture fx, empty dir
# "empty"), saving stdout as RESDIR/<ID>.out and each file written under out/ as RESDIR/<ID>.file.<name>.
run_golden() {
  local pre=$1 res=$2 id mode rest f
  mkdir -p "$res" "$T/empty"; [ -d "$T/fx" ] || mkfixture "$T/fx"
  while IFS=$'\t' read -r id mode rest; do
    case "$id" in "$pre"*) ;; *) continue ;; esac
    eval "set -- $rest"
    rm -rf "$T/out"; mkdir -p "$T/out"
    (cd "$T" && timeout 60 "$SCC" "${ONEW[@]}" "$@" > "$res/$id.out" 2> "$res/$id.err"; echo $? > "$res/$id.rc")
    for f in "$T"/out/*; do [ -f "$f" ] && cp "$f" "$res/$id.file.$(basename "$f")"; done
    echo "$mode" > "$res/$id.mode"; echo "$rest" > "$res/$id.args"
  done < "$PROBES/golden_cmds.txt"
}

# compare_golden PREFIX: run the PREFIX commands with the build under test and compare with probes/golden/.
# Prints one line per mismatch; returns the number of mismatches (0 = all identical).
compare_golden() {
  local pre=$1 bad=0 g id mode name
  run_golden "$pre" "$T/now"
  for g in "$PROBES"/golden/"$pre"*.out "$PROBES"/golden/"$pre"*.file.*; do
    [ -f "$g" ] || continue
    name=$(basename "$g"); id=${name%%.*}; mode=$(cat "$T/now/$id.mode")
    if [ "$(cat "$T/now/$id.rc")" != 0 ]; then
      echo "scc ${ONEW[*]} $(cat "$T/now/$id.args"): exited $(cat "$T/now/$id.rc") (base exits 0): $(head -c 200 "$T/now/$id.err" | tr '\n' ' ')"
      bad=$((bad + 1)); continue
    fi
    if [ ! -f "$T/now/$name" ]; then
      echo "scc ${ONEW[*]} $(cat "$T/now/$id.args"): expected output file ${name#*.file.} was not written"
      bad=$((bad + 1)); continue
    fi
    if [ "$mode" = stream ]; then
      if ! cmp -s <(LC_ALL=C sort "$g") <(LC_ALL=C sort "$T/now/$name") \
         || ! cmp -s <(grep -v ',"fx/' "$g") <(grep -v ',"fx/' "$T/now/$name") \
         || ! cmp -s <(grep -n ',"fx/' "$g" | cut -d: -f1) <(grep -n ',"fx/' "$T/now/$name" | cut -d: -f1); then
        echo "scc ${ONEW[*]} $(cat "$T/now/$id.args"): output differs from the unmodified repo (even ignoring the order of csv-stream rows among themselves)"
        bad=$((bad + 1))
      fi
    elif ! cmp -s "$g" "$T/now/$name"; then
      echo "scc ${ONEW[*]} $(cat "$T/now/$id.args") [${name#*.}]: output differs from the unmodified repo: $(first_diff "$g" "$T/now/$name")"
      bad=$((bad + 1))
    fi
  done
  return $bad
}

# ---- bounded vs unbounded comparison -------------------------------------------------------------------
# One spill directory (outside the scanned tree) is reused by every bounded run of a probe on purpose: spill
# files left behind by earlier runs (they must not be deleted before exit) must not leak into later results.
SPILL=$T/spill
BX=()          # extra arguments for the bounded run only (e.g. --bounded-memory-stats)
BAD=0          # number of failed cases in this probe
HINT=""        # extra line printed after the first mismatch (optional)

# report MSG...: record one failed case; only the first 3 messages are printed (probe output must stay short).
# HINT (if set) is printed once, after the first failing message that involves --sort.
report() {
  [ "$BAD" -lt 3 ] && echo "$*"
  case "$*" in *--sort*) [ "$BAD" = 0 ] && [ -n "$HINT" ] && echo "$HINT" ;; esac
  BAD=$((BAD + 1))
}

# bm DIR K: sets BM to the bounded-mode flags for spill dir DIR and max K
bm() { BM=(--bounded-memory --bounded-memory-dir "$1" --bounded-memory-max-in-memory-files "$2"); }

# ident K MULTI WHICH ARGS...: run `scc ARGS --format-multi MULTI` unbounded and with --bounded-memory (max K).
# MULTI may contain @D@ (a per-run output directory). WHICH is "stdout" or the name of a file written to @D@.
# Compares that output byte for byte; prints a message and increments BAD on mismatch.
ident() {
  local k=$1 multi=$2 which=$3; shift 3
  rm -rf "$T/u" "$T/b"; mkdir -p "$T/u" "$T/b"
  run_scc "$T/u/run" "$@" --format-multi "${multi//@D@/$T/u}"
  if [ "$(rc_of "$T/u/run")" != 0 ]; then
    echo "cannot evaluate: unbounded scc $* --format-multi $multi exited $(rc_of "$T/u/run"): $(head -c 200 "$T/u/run.err")"
    exit 2
  fi
  bm "$SPILL" "$k"
  run_scc "$T/b/run" "${BM[@]}" "${BX[@]}" "$@" --format-multi "${multi//@D@/$T/b}"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "scc --bounded-memory --bounded-memory-max-in-memory-files $k ${BX[*]} $* --format-multi $multi"
  local fu fb
  if [ "$which" = stdout ]; then fu=$T/u/run.out; fb=$T/b/run.out; else fu=$T/u/$which; fb=$T/b/$which; fi
  if [ ! -f "$fu" ]; then echo "cannot evaluate: unbounded run wrote no $which"; exit 2; fi
  if [ ! -f "$fb" ]; then
    report "bounded (max=$k ${BX[*]}) scc $* --format-multi '$multi': $which was not written (the unbounded run writes it)"
    return
  fi
  if ! cmp -s "$fu" "$fb"; then
    report "scc $* --format-multi '$multi': $which with --bounded-memory (max=$k ${BX[*]}) differs from the unbounded output: $(first_diff "$fu" "$fb")"
  fi
}

# stats_of PREFIX: sets NSTATS SPILLS PEAK from the stderr of a run (SPILLS/PEAK are "-" when absent)
stats_of() { read -r NSTATS SPILLS PEAK < <($PY stats "$1.err"); }

finish() {
  if [ "$BAD" -gt 0 ]; then echo "($BAD failing case(s))"; exit 1; fi
  exit 0
}
