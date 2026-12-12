#!/bin/bash
# R1: errors of the new rule have kind `action-pinning`; every step-level action `uses:` is checked
# (first step, later steps, steps of a second job).
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {}" <<'EOF'
action-pinning: {}
EOF
cat > "$P/.github/workflows/multi.yml" <<'EOF'
on: push
jobs:
  first:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@main
      - run: echo hi
      - uses: acme/tool@v1
  second:
    runs-on: ubuntu-latest
    steps:
      - uses: acme/other@latest
EOF
lint
if [ "$LINT_OK" -eq 1 ]; then
  lines=$(pin_lines multi | sort -u | tr '\n' ' ')
  for spec_line in "6:actions/checkout@main" "8:acme/tool@v1" "12:acme/other@latest"; do
    ln=${spec_line%%:*}; spec=${spec_line#*:}
    case " $lines " in
      *" $ln "*) ;;
      *) fail "expected an error of kind \"action-pinning\" at line $ln (step \`uses: $spec\`, not pinned to semver) of .github/workflows/multi.yml $(ctx); action-pinning error lines: [${lines% }]; all kinds reported: $(cut -f3 "$P.tsv" | sort -u | tr '\n' ' ')" ;;
    esac
  done
fi
finish
