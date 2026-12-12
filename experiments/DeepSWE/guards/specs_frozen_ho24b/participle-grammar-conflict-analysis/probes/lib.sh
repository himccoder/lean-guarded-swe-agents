# Shared helpers. A probe's Go test source lives in /guard/probes/<name>.go.txt; the first lines of it are the
# build constraint (optional), "package participle_test" and the imports (fmt, strings, testing, participle).
# ZGID is replaced by the probe id; /guard/probes/common.go.txt is appended.
ZG_OUT=""
zg_build_ok() { # $1 = plain|tag
  [ "$(cat "$GUARD_SHARED/build_$1.rc" 2>/dev/null)" = "0" ]
}
zg_gate() { # $1 = plain|tag ; exits 2 (or 1 when ZG_R0=1) when the tree does not build
  if ! zg_build_ok "$1"; then
    echo "go build ./...$([ "$1" = tag ] && echo ' -tags analyze') failed:"
    head -n 5 "$GUARD_SHARED/build_$1.err" 2>/dev/null
    if [ "${ZG_R0:-0}" = 1 ]; then exit 1; else exit 2; fi
  fi
}
# zg_go <id> <src-name> <tags> : runs the Go probe; sets ZG_RC (0 ok, 1 violation, 2 noinfo, 3 build failure) and ZG_OUT
zg_go() {
  local id="$1" src="$2" tags="$3"
  local f="/app/zz_guard_${id}_${src}_test.go"
  trap "rm -f '$f'" EXIT
  { sed "s/ZGID/${id}/g" "/guard/probes/${src}.go.txt"; sed "s/ZGID/${id}/g" /guard/probes/common.go.txt
    [ "$tags" = analyze ] && [ -z "$ZG_NOAN" ] && sed "s/ZGID/${id}/g" /guard/probes/an.go.txt; } > "$f"
  local targs=()
  [ -n "$tags" ] && targs=(-tags "$tags")
  cd /app
  ZG_OUT=$(timeout 280 go test -v "${targs[@]}" -count=1 -vet=off -gcflags=-e -run "^TestZG${id}_${src}\$" . 2>&1)
  local rc=$?
  rm -f "$f"
  if echo "$ZG_OUT" | grep -q '^GUARD-VIOLATION'; then ZG_RC=1; return; fi
  if echo "$ZG_OUT" | grep -q '\[build failed\]\|^# github.com'; then ZG_RC=3; return; fi
  if [ $rc -ne 0 ]; then ZG_RC=2; return; fi
  if echo "$ZG_OUT" | grep -q '^GUARD-NOINFO'; then ZG_RC=2; return; fi
  ZG_RC=0
}
zg_report() { # prints the relevant lines, exits per ZG_RC. $1 = what to do on build failure (1|2)
  case "$ZG_RC" in
    0) exit 0 ;;
    1) echo "$ZG_OUT" | grep '^GUARD-VIOLATION' | sed 's/^GUARD-VIOLATION: //' | head -n 5; exit 1 ;;
    3) echo "probe did not compile (missing or mismatched interface?):"
       echo "$ZG_OUT" | grep -E 'zz_guard|\.go:[0-9]+' | sed 's#^\./zz_guard_[A-Za-z0-9_]*_test.go#probe#' | head -n 4
       exit "${1:-2}" ;;
    *) echo "$ZG_OUT" | grep '^GUARD-NOINFO' | sed 's/^GUARD-NOINFO: //' | head -n 4
       echo "$ZG_OUT" | grep -E 'panic|FAIL' | head -n 2
       exit 2 ;;
  esac
}
