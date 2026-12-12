#!/bin/bash
# Builds the guard scenario tests (probes/guard_main.rs, probes/guard_name.rs) against the working tree as
# temporary integration tests of the wasmi crate, then runs every scenario once. Outputs go to $GUARD_SHARED.
set -u
D="$(cd "$(dirname "$0")" && pwd)"
S="$GUARD_SHARED"
OUT="$S/out"
mkdir -p "$OUT"
T=/app/crates/wasmi/tests
MAIN="$T/zz_guard_cd_main.rs"
NAME="$T/zz_guard_cd_name.rs"
trap 'rm -f "$MAIN" "$NAME"' EXIT
export CARGO_NET_OFFLINE=true RUST_BACKTRACE=0

# $1 = test target, $2 = key; writes $S/<key>.status = ok | iface | build_failed and $S/<key>_bin
build() {
  local log="$S/$2.log"
  (cd /app && cargo test -p wasmi --test "$1" --no-run) > "$log" 2>&1
  if [ $? -eq 0 ]; then
    local bin
    bin=$(sed -n 's/.*Executable .*(\(.*\))$/\1/p' "$log" | tail -n 1)
    case "$bin" in /*) ;; *) bin="/app/$bin" ;; esac
    if [ -x "$bin" ] && cp "$bin" "$S/$2_bin"; then echo ok > "$S/$2.status"; return 0; fi
    echo build_failed > "$S/$2.status"; return 1
  fi
  if grep -q -- "--> crates/wasmi/tests/zz_guard_cd_" "$log"; then
    # compile errors located in the guard scenario itself: the API it uses (the task's interface) is missing/different
    python3 -I - "$log" > "$S/$2.iface" <<'PY'
import re, sys
lines = open(sys.argv[1], errors="replace").read().splitlines()
msgs = []
for i, l in enumerate(lines):
    if re.match(r"^error(\[E\d+\])?: ", l) and any("--> crates/wasmi/tests/zz_guard_cd_" in x for x in lines[i + 1:i + 3]):
        src = ""
        for x in lines[i + 1:i + 12]:
            m = re.match(r"^\s*\d+\s*\|\s(.*)$", x)
            if m and m.group(1).strip():
                src = m.group(1).strip()
                break
        msgs.append(f"{l.strip()}  [in: {src}]" if src else l.strip())
seen, keys = [], set()
for m in msgs:
    k = m.split("  [in:")[0]
    if k not in keys:
        keys.add(k)
        seen.append(m)
print("Code using the task's API did not compile (expected Config::generate_coredump(bool), "
      "Config::coredump_executable_name(..) and wasmi::Error::coredump() -> Option<&[u8]>):")
for m in seen[:3]:
    print("  " + m[:300])
PY
    echo iface > "$S/$2.status"
  else
    echo build_failed > "$S/$2.status"
  fi
  return 1
}

run_all() {  # $1 = key
  local bin="$S/$1_bin" t
  for t in $("$bin" --list 2>/dev/null | sed -n 's/: test$//p'); do
    GUARD_OUT="$OUT" timeout 120 "$bin" --exact "$t" --test-threads=1 > "$S/run_$t.log" 2>&1
    echo $? > "$S/run_$t.rc"
  done
}

cp "$D/guard_main.rs" "$MAIN"
build zz_guard_cd_main main && run_all main
rm -f "$MAIN"

# coredump_executable_name: accept a &str-like parameter or a String parameter.
sed 's/__NAME_ARG__/"guard-exé"/' "$D/guard_name.rs" > "$NAME"
if ! build zz_guard_cd_name name; then
  cp "$S/name.status" "$S/name.status.first"; cp "$S/name.log" "$S/name.log.first"
  [ -f "$S/name.iface" ] && cp "$S/name.iface" "$S/name.iface.first"
  sed 's/__NAME_ARG__/String::from("guard-exé")/' "$D/guard_name.rs" > "$NAME"
  if ! build zz_guard_cd_name name; then
    mv "$S/name.status.first" "$S/name.status"; mv "$S/name.log.first" "$S/name.log"
    [ -f "$S/name.iface.first" ] && mv "$S/name.iface.first" "$S/name.iface"
  fi
fi
rm -f "$NAME"
[ "$(cat "$S/name.status")" = ok ] && run_all name
echo "main: $(cat "$S/main.status")  name: $(cat "$S/name.status")"
exit 0
