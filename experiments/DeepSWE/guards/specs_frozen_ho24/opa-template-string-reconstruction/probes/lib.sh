# shared helpers; sourced by probes. Expects GUARD_TMP, GUARD_SHARED.
P=/guard/probes/policies
OPA="$GUARD_SHARED/opa"
PGO="$GUARD_SHARED/partialgo"
[ -x "$OPA" ] || { echo "probe setup: opa binary not built"; exit 2; }
command -v jq >/dev/null || { echo "probe setup: jq missing"; exit 2; }
T="$GUARD_TMP"; mkdir -p "$T"

# split_out FILE DIR : splits '# Query N' / '# Module N' sections into DIR/q<N>.txt and DIR/m<N>.rego
split_out() {
  mkdir -p "$2"; rm -f "$2"/q*.txt "$2"/m*.rego
  awk -v d="$2" '
    /^# Query [0-9]+$/ { f = d "/q" $3 ".txt"; next }
    /^# Module [0-9]+$/ { f = d "/m" $3 ".rego"; next }
    f != "" { print > f }' "$1"
}

# partial_src QUERY OUT : residual in --format=source; exit 1 (violation) if opa fails
partial_src() {
  if ! "$OPA" eval --partial --format=source -d $P/tpl.rego -d $P/data.json "$1" > "$2" 2> "$2.err"; then
    echo "opa eval --partial --format=source '$1' failed: $(head -c 300 "$2.err")"; exit 1
  fi
}

NORM='{any: ((.result // [])|length>0), xs: ([(.result // [])[] | .bindings.x] | unique)}'

# sem_check QUERY LABEL : residual (re-evaluated with concrete input) must agree with full evaluation
sem_check() {
  local q="$1" out="$T/sem_$$.src" d="$T/sem_$$.d"
  partial_src "$q" "$out"
  split_out "$out" "$d"
  local mods=""; for m in "$d"/m*.rego; do [ -f "$m" ] && mods="$mods -d $m"; done
  for inp in in1 in2; do
    local want got=""
    want=$("$OPA" eval -d $P/tpl.rego -d $P/data.json -i $P/$inp.json -f json "$q" 2>/dev/null | jq -c "$NORM") || { echo "probe: full eval failed for $q"; exit 2; }
    local parts=""
    for qf in "$d"/q*.txt; do
      [ -f "$qf" ] || continue
      local body; body=$(grep -v '^[[:space:]]*$' "$qf" | paste -sd';' - | sed 's/;/; /g')
      local r; r=$("$OPA" eval $mods -i $P/$inp.json -f json "$body" 2> "$T/err_$$") || {
        echo "residual query for '$q' does not evaluate (parse/eval error: $(head -c 200 "$T/err_$$")); residual was: $body"; exit 1; }
      parts="$parts$(echo "$r" | jq -c "$NORM")"$'\n'
    done
    got=$(echo "$parts" | grep . | jq -s -c '{any: (map(.any)|any), xs: (map(.xs)|add // [] | unique)}')
    [ -n "$got" ] || got='{"any":false,"xs":[]}'
    if [ "$want" != "$got" ]; then
      echo "query '$q', input $inp: full evaluation gives $want but the residual queries give $got"; exit 1
    fi
  done
}

# no_leak QUERY : source output must not mention internal.template_string
no_leak() {
  local out="$T/leak_$$.src"; partial_src "$1" "$out"
  if grep -q 'internal\.template_string' "$out"; then
    echo "opa eval --partial --format=source for query '$1' still exposes internal.template_string:"
    grep -m3 'internal\.template_string' "$out" | cut -c1-300; exit 1
  fi
}
