#!/bin/bash
# Runs the existing oxvg_optimiser unit + snapshot tests (cargo test, release), writes passing ids to $1.
OUT="$1"
cd /app || exit 2
export INSTA_UPDATE=no CI=1 CARGO_NET_OFFLINE=true
LOG="${GUARD_TMP:-/tmp}/cargotest.log"
cargo test --release -p oxvg_optimiser --lib --tests --no-fail-fast >"$LOG" 2>&1
if ! grep -q "^test .* \.\.\. " "$LOG"; then echo "no test output"; tail -20 "$LOG"; exit 2; fi
python3 - "$LOG" "$OUT" <<'PY'
import re, sys
bin_ = "?"
ids = []
for line in open(sys.argv[1], errors="replace"):
    m = re.match(r"\s+Running (?:unittests )?(\S+)", line)
    if m:
        bin_ = m.group(1)
        continue
    m = re.match(r"test (\S+) \.\.\. ok$", line)
    if m:
        ids.append("%s::%s" % (bin_, m.group(1)))
open(sys.argv[2], "w").write("\n".join(sorted(set(ids))) + "\n")
print("passing:", len(ids))
PY
exit 0
