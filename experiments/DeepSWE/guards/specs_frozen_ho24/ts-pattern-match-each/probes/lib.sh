# usage: run_ts_probe <name>   (copies probes/ts/<name>.test.ts into /app/tests/zz_guard_<name>.test.ts and runs jest on it)
run_ts_probe() {
  local name="$1"
  local dst="/app/tests/zz_guard_${name}.test.ts"
  cp "/guard/probes/ts/${name}.test.ts" "$dst" || exit 2
  trap 'rm -f "$dst"' EXIT
  local out="$GUARD_TMP/jest_${name}.log"
  (cd /app && FORCE_COLOR=0 timeout 280 npx jest "tests/zz_guard_${name}.test.ts" --ci --no-cache --colors=false > "$out" 2>&1)
  local rc=$?
  if [ $rc -eq 0 ]; then exit 0; fi
  if ! grep -qE "^Tests:|^Test Suites:" "$out"; then
    echo "probe could not evaluate (jest did not run):"; tail -5 "$out"; exit 2
  fi
  sed -E 's/\x1b\[[0-9;]*m//g' "$out" > "$out.plain"
  if grep -qE "TS(2305|2724|2339|2349|2554|2551).*matchEach|matchEach.*(is not a function|has no exported member)|no exported member 'matchEach'" "$out.plain"; then
    echo "matchEach is missing or lacks a required method/export (src/index.ts must export matchEach):"
  else
    echo "check '${name}' failed on this working tree:"
  fi
  grep -E "● .*›|error TS|Expected|Received|Cannot find|is not a function|TypeError|Unused '@ts-expect-error'" "$out.plain" | cut -c1-240 | awk '!s[$0]++' | head -4
  exit 1
}
