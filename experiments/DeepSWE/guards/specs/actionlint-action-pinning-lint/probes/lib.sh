# shellcheck shell=bash
# Shared helpers for the action-pinning probes.  Usage:  . /guard/probes/lib.sh
#
# Each probe builds throwaway GitHub projects under $GUARD_TMP (a dir with .git/ and .github/workflows/,
# optionally .github/actionlint.yaml), runs the actionlint CLI built by setup.sh on them with
# `-format '{{json .}}'`, and looks only at errors whose kind is "action-pinning".
set -u

AL="$GUARD_SHARED/actionlint"
if [ ! -x "$AL" ]; then
  echo "could not evaluate: the actionlint CLI was not built by probes/setup.sh (go build ./cmd/actionlint failed)"
  exit 2
fi
command -v jq >/dev/null 2>&1 || { echo "could not evaluate: jq is not available"; exit 2; }

SHA40=8e5e7e5ab8b370d6c329ec480221332ada57f0ab     # 40 lowercase hex chars
NFAIL=0
MSGS=()
LINT_OK=0

fail() { NFAIL=$((NFAIL + 1)); MSGS+=("$*"); }

finish() {
  if [ "$NFAIL" -eq 0 ]; then echo "OK: requirement holds"; exit 0; fi
  local i=0 m
  for m in "${MSGS[@]}"; do
    i=$((i + 1))
    [ "$i" -le 4 ] && echo "$m"
  done
  [ "$NFAIL" -gt 4 ] && echo "... and $((NFAIL - 4)) more violation(s) of this requirement"
  exit 1
}

# new_proj NAME: fresh project $P (git repo root with .github/workflows), no config file
new_proj() {
  P="$GUARD_TMP/$1"
  rm -rf "$P" "$P.cases"
  mkdir -p "$P/.git" "$P/.github/workflows"
  : > "$P.cases"
  CFG_DESC="no actionlint.yaml"
  ARGS_DESC=""
  LINT_OK=0
}

# set_config DESC < yaml : write $P/.github/actionlint.yaml; DESC is a one-line summary used in messages
set_config() { CFG_DESC="actionlint.yaml {$1}"; cat > "$P/.github/actionlint.yaml"; }

# step NAME SPEC: workflow NAME.yml whose single job has the single step `- uses: SPEC`
step() {
  cat > "$P/.github/workflows/$1.yml" <<EOF
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: $2
EOF
  printf '%s\t%s\n' "$1" "step \`uses: $2\` (.github/workflows/$1.yml)" >> "$P.cases"
}

# reuse NAME SPEC: workflow NAME.yml whose single job calls a reusable workflow with `uses: SPEC`
reuse() {
  cat > "$P/.github/workflows/$1.yml" <<EOF
on: push
jobs:
  call:
    uses: $2
EOF
  printf '%s\t%s\n' "$1" "reusable workflow call \`jobs.call.uses: $2\` (.github/workflows/$1.yml)" >> "$P.cases"
}

desc_of() { awk -F'\t' -v n="$1" '$1 == n { print $2; exit }' "$P.cases"; }
ctx() { echo "[$CFG_DESC${ARGS_DESC:+; CLI: $ARGS_DESC}]"; }

# lint [ARGS...]: run actionlint (repository mode) in $P. Sets LINT_OK=1 when it ran (exit 0 or 1).
lint() {
  ARGS_DESC="$*"
  (cd "$P" && "$AL" -no-color -shellcheck= -pyflakes= -format '{{json .}}' "$@") > "$P.json" 2> "$P.err"
  AL_RC=$?
  LINT_OK=0
  if [ "$AL_RC" -ne 0 ] && [ "$AL_RC" -ne 1 ]; then
    fail "actionlint ${ARGS_DESC:+$ARGS_DESC }exited $AL_RC (expected it to lint, exit 0/1) $(ctx): $(head -1 "$P.err" | head -c 200)"
    return 1
  fi
  if ! jq -r '.[]? | [.filepath, (.line | tostring), .kind, .message] | @tsv' "$P.json" > "$P.tsv" 2> "$P.jqerr"; then
    echo "could not evaluate: stdout of actionlint -format '{{json .}}' is not a JSON array: $(head -c 200 "$P.json")"
    exit 2
  fi
  LINT_OK=1
  return 0
}

# pin_msgs NAME: messages of action-pinning errors reported in .github/workflows/NAME.yml
pin_msgs() {
  awk -F'\t' -v f="$1.yml" '$3 == "action-pinning" && ($1 == ".github/workflows/" f || substr($1, length($1) - length(f)) == "/" f) { print $4 }' "$P.tsv"
}

# pin_lines NAME: line numbers of action-pinning errors in NAME.yml
pin_lines() {
  awk -F'\t' -v f="$1.yml" '$3 == "action-pinning" && ($1 == ".github/workflows/" f || substr($1, length($1) - length(f)) == "/" f) { print $2 }' "$P.tsv"
}

# expect_flag NAME [NOTE]: at least one action-pinning error must be reported for NAME.yml
expect_flag() {
  [ "$LINT_OK" -eq 1 ] || return 0
  if [ -z "$(pin_msgs "$1")" ]; then
    fail "expected an action-pinning error for $(desc_of "$1")${2:+ ($2)} $(ctx), but none was reported"
  fi
}

# expect_clean NAME [NOTE]: no action-pinning error may be reported for NAME.yml
expect_clean() {
  [ "$LINT_OK" -eq 1 ] || return 0
  local m
  m=$(pin_msgs "$1" | head -1)
  if [ -n "$m" ]; then
    fail "expected NO action-pinning error for $(desc_of "$1")${2:+ ($2)} $(ctx), but got: $m"
  fi
}
