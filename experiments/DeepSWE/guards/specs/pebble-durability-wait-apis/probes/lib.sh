#!/bin/bash
# usage: lib.sh <TestName suffix, e.g. R3>
# exit 0 holds, 1 violated (GUARD_VIOLATION lines), 2 no info. For R0 any failure is exit 1.
ids=$1
rid=${ids%%+*}
pat=${ids//+/|}
fail=2; [ "$rid" = "R0" ] && fail=1
if [ -f "$GUARD_SHARED/ENV_FAILED" ]; then echo "probe environment problem: $(head -c 300 $GUARD_SHARED/build.log)"; exit 2; fi
if [ -f "$GUARD_SHARED/BUILD_FAILED" ]; then
  echo "the package (or the probe's use of the required API) does not compile:"
  grep -v '^#' "$GUARD_SHARED/build.log" | head -n 5 | cut -c1-300
  exit $fail
fi
if [ ! -x "$GUARD_SHARED/guard.test" ]; then echo "probe binary missing (setup did not run?)"; exit 2; fi
out=$GUARD_TMP/out.txt
cd /app
timeout 270 "$GUARD_SHARED/guard.test" -test.run "^Test(${pat})\$" -test.v -test.timeout 260s >"$out" 2>&1
rc=$?
if grep -q '^GUARD_VIOLATION' "$out"; then
  grep '^GUARD_VIOLATION' "$out" | head -n 5 | sed 's/^GUARD_VIOLATION: //' | cut -c1-400
  exit 1
fi
allpass=1
for i in ${ids//+/ }; do grep -q -- "--- PASS: Test${i} " "$out" || allpass=0; done
if [ $rc -eq 0 ] && [ $allpass -eq 1 ]; then exit 0; fi
if grep -q '^GUARD_NOINFO' "$out"; then grep '^GUARD_NOINFO' "$out" | head -n 3 | cut -c1-300; else tail -n 5 "$out" | cut -c1-300; fi
[ "$rid" = "R0" ] && echo "R0: smoke test failed (see above)"
exit $fail
