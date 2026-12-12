#!/bin/bash
# Build a tiny driver (runs anko scripts through vm.Execute) into $GUARD_SHARED.
set -u
D=/app/zz_guard_driver
mkdir -p "$D" "$GUARD_SHARED"
trap 'rm -rf "$D"' EXIT
sed 's/os.ReadFile/ioutil.ReadFile/; s#"fmt"#"fmt"\n\t"io/ioutil"#' /guard/probes/driver.go.txt > "$D/main.go"
cd /app && go build -o "$GUARD_SHARED/driver" ./zz_guard_driver 2>"$GUARD_SHARED/build.err" || { echo "driver build failed"; cat "$GUARD_SHARED/build.err" | head -5; exit 2; }
exit 0
