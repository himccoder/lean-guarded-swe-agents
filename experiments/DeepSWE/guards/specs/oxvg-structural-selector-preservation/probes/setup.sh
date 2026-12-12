#!/bin/bash
# Build a test binary (runner) from the current working tree into $GUARD_SHARED.
cd /app || exit 2
F=crates/oxvg_optimiser/tests/zz_guard_runner.rs
mkdir -p crates/oxvg_optimiser/tests
cp /guard/probes/zz_guard_runner.rs $F
cleanup(){ rm -f $F; rmdir crates/oxvg_optimiser/tests 2>/dev/null; true; }
trap cleanup EXIT
cargo test --release -p oxvg_optimiser --test zz_guard_runner --no-run >"$GUARD_SHARED/build.out" 2>"$GUARD_SHARED/build.err"
rc=$?
BIN=$(grep -o 'target/[^)]*zz_guard_runner-[0-9a-f]*' "$GUARD_SHARED/build.err" | tail -1)
[ -n "$BIN" ] && BIN="/app/$BIN"
if [ $rc -ne 0 ] || [ -z "$BIN" ]; then
  echo "BUILD FAILED" > "$GUARD_SHARED/build_failed"
  grep -v "^ *Compiling\|^ *Finished" "$GUARD_SHARED/build.err" | head -30 > "$GUARD_SHARED/build_error.txt"
  exit 0
fi
cp "$BIN" "$GUARD_SHARED/runner"
exit 0
