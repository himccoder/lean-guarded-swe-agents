# Shared helpers for the expr-try-catch-errors probes.
# The harness (probes/harness/main.go) is a small Go program built against /app
# through a `replace` directive; it only uses pre-existing public API
# (expr.Compile, expr.Env, expr.Run, file.Error).

HARNESS_SRC=/guard/probes/harness

build_harness() {
  local dir="$1"
  rm -rf "$dir" && mkdir -p "$dir/src" || return 1
  cp "$HARNESS_SRC/main.go" "$dir/src/main.go" || return 1
  cat > "$dir/src/go.mod" <<'GOMOD'
module guardharness

go 1.18

require github.com/expr-lang/expr v0.0.0

replace github.com/expr-lang/expr => /app
GOMOD
  (cd "$dir/src" && GOFLAGS=-mod=mod GOPROXY=off GOWORK=off go build -o "$dir/exprcheck" .) > "$dir/build.log" 2>&1
}

ensure_harness() {
  if [ -n "${GUARD_SHARED:-}" ] && [ -x "$GUARD_SHARED/exprcheck" ]; then
    HARNESS="$GUARD_SHARED/exprcheck"
    return 0
  fi
  if ! build_harness "$GUARD_TMP/harness"; then
    echo "probe harness could not be built against /app (go build of the expr module failed):"
    grep -v '^#' "$GUARD_TMP/harness/build.log" | head -n 3
    exit 2
  fi
  HARNESS="$GUARD_TMP/harness/exprcheck"
}

# run_cases <cases.json>: exits with the harness verdict (0 holds, 1 violated, 2 no info).
run_cases() {
  ensure_harness
  "$HARNESS" "$1"
  local rc=$?
  case $rc in
    0|1) exit $rc ;;
    *) echo "probe harness exited with status $rc"; exit 2 ;;
  esac
}
