# shared helpers. Usage: source /guard/probes/lib.sh
RUNNER="$GUARD_SHARED/runner"
if [ ! -x "$RUNNER" ]; then
  if [ "${GUARD_R0:-0}" = 1 ]; then
    echo "the anko module (vm package) does not build with the guard runner:"; tail -8 "$GUARD_SHARED/build.log" 2>/dev/null; exit 1
  fi
  echo "runner not built (repo does not compile or setup failed); no information"; tail -5 "$GUARD_SHARED/build.log" 2>/dev/null; exit 2
fi

# run MODE SCRIPT -> sets R (first line of output)
run() {
  R=$(timeout 60 "$RUNNER" "$1" "$2" 2>&1 | head -c 2000 | head -3)
  case "$R" in
    NOFIELD*) if [ "${GUARD_R0:-0}" = 1 ]; then echo "vm.Options has no bool field TypedBindings"; exit 1; fi
              echo "vm.Options.TypedBindings missing; cannot evaluate"; exit 2;;
  esac
}
# precondition-style failures: parse errors of the new syntax or panics mean we cannot evaluate
unevaluable() { case "$R" in ERR\|*"syntax error"*|*panic*|*goroutine*) echo "cannot evaluate: script [$1] gave: $R"; exit 2;; esac; }

# expect_ok MODE SCRIPT TYPE VALUE : script must succeed with that result
expect_ok() {
  run "$1" "$2"; unevaluable "$2"
  if [ "$R" != "OK|$3|$4" ]; then
    echo "TypedBindings=$1, script: $2"; echo "expected result $3 $4, observed: $R"; exit 1
  fi
}
# expect_ok_any MODE SCRIPT : script must succeed (no error)
expect_ok_any() {
  run "$1" "$2"; unevaluable "$2"
  case "$R" in OK\|*) ;; *) echo "TypedBindings=$1, script: $2"; echo "expected no error, observed: $R"; exit 1;; esac
}
# expect_err MODE SCRIPT SUBSTR... : script must fail with an error containing every SUBSTR
expect_err() {
  local mode="$1" script="$2"; shift 2
  run "$mode" "$script"; unevaluable "$script"
  case "$R" in
    ERR\|*) ;;
    *) echo "TypedBindings=$mode, script: $script"; echo "expected an error containing: $*; but it succeeded: $R"; exit 1;;
  esac
  local s
  for s in "$@"; do
    case "$R" in *"$s"*) ;; *) echo "TypedBindings=$mode, script: $script"; echo "error message must contain '$s'; observed: $R"; exit 1;; esac
  done
}
# no_type_error MODE SCRIPT : script must not fail with a 'type error'
no_type_error() {
  run "$1" "$2"; unevaluable "$2"
  case "$R" in *"type error"*) echo "TypedBindings=$1, script: $2"; echo "expected no type error; observed: $R"; exit 1;; esac
  case "$R" in OK\|*) ;; *) echo "cannot evaluate: [$2] gave: $R"; exit 2;; esac
}
