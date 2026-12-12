# shared helpers. Usage: source /guard/probes/lib.sh; run_gc; expect ID 'ref' 'reason' ...
export GOFLAGS=-mod=mod GOTOOLCHAIN=local GOPROXY=off
FXSRC=/guard/probes/fixture
run_gc() {
  # args: optional extra checker names
  if [ ! -x "$GUARD_SHARED/gc" ]; then
    echo "go-critic CLI (./cmd/go-critic) failed to build: $(head -c 400 "$GUARD_SHARED/build.err" 2>/dev/null | head -3)"
    exit 1
  fi
  rm -rf "$GUARD_TMP/fx"; cp -r "$FXSRC" "$GUARD_TMP/fx"
  ( cd "$GUARD_TMP/fx" && "$GUARD_SHARED/gc" check -enable brokenDocLink ./... >"$GUARD_TMP/out.txt" 2>&1 )
  OUT="$GUARD_TMP/out.txt"
  if grep -qiE 'unknown checker|not found|no checker|unsupported' "$OUT" && ! grep -q 'brokenDocLink:' "$OUT"; then
    echo "go-critic check -enable brokenDocLink: checker 'brokenDocLink' is not registered: $(head -c 200 "$OUT" | head -2)"
    exit 1
  fi
  if grep -qE 'typecheck|cannot find package|go: ' "$OUT" && ! grep -q 'brokenDocLink:' "$OUT"; then
    # fixture could not be loaded: probe problem
    exit 2
  fi
}
FAILS=0
MSGS=""
declare_fail() { FAILS=$((FAILS+1)); MSGS="$MSGS$1"$'\n'; }
declid() { grep -n "// @$2\$" "$FXSRC/$1" | head -1 | cut -d: -f1; }
# expect FILE ID REF REASON : exactly a diagnostic on the declaration line containing "[REF]: REASON"
expect() {
  local f=$1 id=$2 ref=$3 reason=$4 line
  line=$(declid "$f" "$id")
  [ -n "$line" ] || { echo "probe bug: marker $id"; exit 2; }
  if ! grep -F "$f:$line:" "$OUT" | grep -qF "[$ref]: $reason"; then
    local got
    got=$(grep -F "$f:$line:" "$OUT" | head -1 | sed 's/^.*brokenDocLink: *//')
    [ -z "$got" ] && got=$(grep -F "[$ref]" "$OUT" | head -1)
    [ -z "$got" ] && got="(no diagnostic)"
    declid_c=$(grep -n "$id" "$FXSRC/$f" | head -1 | cut -d: -f1)
    declare_fail "doc comment of $id ($f line $line): expected diagnostic at the declaration line: [$ref]: $reason ; observed: $got"
  fi
}
finish() {
  if [ $FAILS -gt 0 ]; then printf '%s' "$MSGS" | head -5; exit 1; fi
  exit 0
}
# noexpect FILE ID : no brokenDocLink diagnostic on the declaration line or on the lines of its doc comment
noexpect() {
  local f=$1 id=$2 line start
  line=$(declid "$f" "$id")
  [ -n "$line" ] || { echo "probe bug: marker $id"; exit 2; }
  # doc comment: contiguous // lines directly above
  start=$line
  while [ $start -gt 1 ] && sed -n "$((start-1))p" "$FXSRC/$f" | grep -q '^\s*//'; do start=$((start-1)); done
  local l bad=""
  for l in $(seq $start $line); do
    if grep -F "$f:$l:" "$OUT" | grep -q 'brokenDocLink\|\]: '; then bad=$(grep -F "$f:$l:" "$OUT" | head -1 | sed 's/^.*brokenDocLink: *//'); break; fi
  done
  [ -n "$bad" ] && declare_fail "doc comment of $id ($f line $line) is valid but was reported: $bad"
}
