# usage: guard_run_cases <json-file>; exits 0/1/2 per probe contract
guard_run_cases() {
  local f="$1"
  [ -x "$GUARD_SHARED/guard.test" ] || { echo "setup did not build guard test binary"; exit 2; }
  local out
  out=$(cd /app/promql/promqltest && GUARD_CASES="$f" timeout 250 "$GUARD_SHARED/guard.test" -test.run '^TestGuardSort$' -test.count=1 2>&1)
  local rc=$?
  if echo "$out" | grep -q '^GUARD_VIOLATION'; then
    echo "$out" | grep '^GUARD_VIOLATION' | head -3 | sed 's/^GUARD_VIOLATION //' | cut -c1-600
    exit 1
  fi
  if [ $rc -ne 0 ]; then echo "probe harness error (rc=$rc): $(echo "$out" | tail -5)"; exit 2; fi
  exit 0
}
