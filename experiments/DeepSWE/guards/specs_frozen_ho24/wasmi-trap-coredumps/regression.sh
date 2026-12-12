#!/bin/bash
# Runs existing tests with cargo-nextest and writes the IDs (<binary>::<test path>) of passing tests to $1:
#   1. the wasmi crate's lib + integration tests (the set the image warms; default features);
#   2. the wasmi_wast spec-testsuite runner (exercises every trap path of the executor), in its own invocation so
#      its wasmi features (simd, extra-checks, ...) do not change the features of run 1.
OUTF="${1:?usage: regression.sh <out_file>}"
cd /app || exit 2
export CARGO_NET_OFFLINE=true
J=/app/target/nextest/junit/junit.xml
LOG="${GUARD_TMP:-/tmp}/regression_nextest.log"
: > "$OUTF"
ran=0
for pkg in wasmi wasmi_wast; do
  rm -f "$J"
  echo "== $pkg" >> "$LOG"
  cargo nextest run -p "$pkg" --tests --lib --no-fail-fast --config-file /opt/nextest/nextest.toml --profile junit \
    >> "$LOG" 2>&1
  rc=$?
  echo "$pkg: nextest exit $rc"; grep -E "Summary|error(\[|:)" "$LOG" | tail -n 2
  [ -s "$J" ] || continue
  ran=1
  python3 -I - "$J" "$OUTF" <<'PY'
import sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
ids = [f"{tc.get('classname')}::{tc.get('name')}" for tc in root.iter("testcase")
       if not any(ch.tag in ("failure", "error", "skipped") for ch in tc)]
with open(sys.argv[2], "a") as f:
    f.write("".join(i + "\n" for i in sorted(set(ids))))
print(f"{len(ids)} passing tests recorded")
PY
done
[ "$ran" = 1 ] || exit 2
exit 0
