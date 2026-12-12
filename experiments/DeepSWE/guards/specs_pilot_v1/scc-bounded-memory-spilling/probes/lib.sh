# Shared helpers for the scc-bounded-memory-spilling probes.  Usage: . /guard/probes/lib.sh
# The scc binary is built once by probes/setup.sh into $GUARD_SHARED/scc (never inside /app).
# Every scc run happens with cwd $T (= $GUARD_TMP) unless RUN_CWD is set; fixtures are created under $T.

SCC="${GUARD_SHARED:-/tmp/guard/shared}/scc"
T="${GUARD_TMP:-/tmp/guard/tmp}"
mkdir -p "$T"
CSVS_HEADER='Language,Provider,Filename,Lines,Code,Comments,Blanks,Complexity,Bytes,Uloc'

need_scc() {
  if [ ! -x "$SCC" ]; then
    echo "could not evaluate: scc binary was not built by setup.sh ($SCC missing). $(tail -c 300 "${GUARD_SHARED:-/tmp/guard/shared}/build.log" 2>/dev/null | tr '\n' ' ')"
    exit 2
  fi
}

# run P args...  -> stdout in $T/P.out, stderr in $T/P.err, exit status in RC
run() {
  local p=$1; shift
  (cd "${RUN_CWD:-$T}" && "$SCC" "$@") >"$T/$p.out" 2>"$T/$p.err"
  RC=$?
  echo "$RC" > "$T/$p.rc"
}

# bounded P DIR MAX args...  -> run P with --bounded-memory --bounded-memory-dir DIR --bounded-memory-max-in-memory-files MAX args...
bounded() {
  local p=$1 d=$2 m=$3; shift 3
  run "$p" --bounded-memory --bounded-memory-dir "$d" --bounded-memory-max-in-memory-files "$m" "$@"
}

# Exit 1 (missing interface) if scc rejected one of the new flags as unknown.
no_unknown_flag() {
  local f
  f=$(cat "$T/$1.out" "$T/$1.err" 2>/dev/null | grep -o "unknown flag: --bounded-memory[a-z-]*" | head -1)
  if [ -n "$f" ]; then
    echo "scc rejected the new CLI flag ($f): the --bounded-memory* flags are not implemented"
    exit 1
  fi
}

# expect_ok P "description": the run must have exited 0 (and not rejected a new flag)
expect_ok() {
  no_unknown_flag "$1"
  if [ "$RC" -ne 0 ]; then
    echo "expected exit 0 for: $2; got exit $RC; stderr: $(head -c 300 "$T/$1.err" | tr '\n' ' ')"
    exit 1
  fi
}

# ref_ok P "description": a reference (unbounded) run must have exited 0, else the probe cannot evaluate
ref_ok() {
  if [ "$RC" -ne 0 ]; then
    echo "could not evaluate: unbounded reference run failed ($2, exit $RC): $(head -c 200 "$T/$1.err" | tr '\n' ' ')"
    exit 2
  fi
}

# same_bytes A B "what": compare two files byte for byte, report the first difference
same_bytes() {
  if ! cmp -s "$1" "$2"; then
    echo "$3: bounded output differs from unbounded output ($(cmp "$1" "$2" 2>&1 | head -1 | sed "s|$T/||g"))"
    echo "  unbounded starts: $(head -c 150 "$1" | tr '\n' '|')"
    echo "  bounded   starts: $(head -c 150 "$2" | tr '\n' '|')"
    exit 1
  fi
}

# stats_lines P: the stderr lines of run P that start with "bounded-memory:"
stats_lines() { grep '^bounded-memory:' "$T/$1.err"; }
# stats_field LINE NAME: integer value of field NAME=<int> in LINE (empty if absent)
stats_field() { printf '%s\n' "$1" | grep -oE "(^|[^A-Za-z0-9_])$2=[0-9]+" | head -1 | sed -E "s/.*$2=//"; }

# ---------------------------------------------------------------- fixtures
# block LANG N: N blocks of 4 lines each (1 comment, 2 code lines incl. one `if`, 1 blank)
block() {
  local lang=$1 n=$2 i c
  case $lang in py|sh) c='#' ;; *) c='//' ;; esac
  for ((i = 1; i <= n; i++)); do
    printf '%s note %d\n' "$c" "$i"
    case $lang in
      py) printf 'if v%d > 1: v%d = 2\nprint("x%d")\n\n' "$i" "$i" "$i" ;;
      sh) printf 'if [ "$v%d" ]; then echo %d; fi\necho "x%d"\n\n' "$i" "$i" "$i" ;;
      *)  printf 'if (v%d > 1) { v%d = 2; }\nfoo("x%d");\n\n' "$i" "$i" "$i" ;;
    esac
  done
}
LANGS=(go py js c java sh)

# flat NAME PREFIX ORDER: $T/NAME with 20 files in one directory, names PREFIX01..PREFIX20 (the 20th has a
# space and a double quote in its name). ORDER=desc: name order == strictly decreasing lines/code/...;
# ORDER=asc: name order == strictly increasing lines.
flat() {
  local d=$T/$1 pre=$2 order=$3 k n ext name
  mkdir -p "$d"
  for ((k = 1; k <= 20; k++)); do
    ext=${LANGS[$(((k - 1) % 6))]}
    name=$(printf '%s%02d.%s' "$pre" "$k" "$ext")
    [ "$k" -eq 20 ] && name="$pre"'20 q"t.py' && ext=py
    if [ "$order" = desc ]; then n=$((21 - k)); else n=$k; fi
    block "$ext" "$n" > "$d/$name"
  done
}

# mktree NAME: $T/NAME with 30 files in 4 sub-directories, several languages, unique file names
mktree() {
  local d=$T/$1 k ext sub
  local subs=(src lib scripts docs)
  for ((k = 1; k <= 26; k++)); do
    ext=${LANGS[$((k % 6))]}
    sub=${subs[$((k % 4))]}
    mkdir -p "$d/$sub"
    block "$ext" $(((k * 7) % 13 + 1)) > "$d/$sub/t$(printf %02d "$k").$ext"
  done
  printf '# Title\n\nSome text.\n\n## More\n\ntext\n' > "$d/docs/readme_t.md"
  printf 'a: 1\n# c\nb:\n  - 2\n' > "$d/src/conf_t.yaml"
  printf '/* multi\n   line */\nint main() { return 0; }\n' > "$d/lib/mainx.c"
  printf '{"k": [1, 2, 3]}\n' > "$d/scripts/data_t.json"
}

# sorted_files NAME: FILES = the files of $T/NAME as paths relative to $T ("NAME/x"), sorted bytewise
sorted_files() {
  FILES=()
  while IFS= read -r -d '' f; do FILES+=("$f"); done < <(cd "$T" && find "$1" -maxdepth 1 -type f -print0 | LC_ALL=C sort -z)
}

# Unbounded runs whose outputs on the unmodified repository are stored in probes/golden/ (requirement R23).
GOLDEN=(g1 g2 g3 g4 g5 g6)
golden_runs() {
  flat fd a desc; mktree tr; sorted_files fd
  run g1 --format-multi "tabular:stdout,wide:stdout,json:stdout,json2:stdout,csv:stdout" tr
  run g2 --by-file --format-multi "csv:stdout" tr
  run g3 --format csv-stream --file-process-job-workers 1 "${FILES[@]}"
  run g4 --format-multi "json:stdout,csv-stream:stdout,csv:stdout" --file-process-job-workers 1 "${FILES[@]}"
  run g5 tr
  run g6 --format json2 --sort lines tr
}
