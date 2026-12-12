#!/bin/bash
source /guard/probes/lib.sh
# preserve: non-template partial output unchanged; fully-known template still folds to a constant;
# ordinary (non-partial) evaluation of template strings still works
out="$T/r10.src"; partial_src 'data.q.plain = x' "$out"
if [ "$(grep -v '^$' "$out" | tr -d ' ')" != "$(printf '# Query 1\nx=input.x+1\n' | tr -d ' ')" ]; then
  echo "query 'data.q.plain = x' (plain := input.x + 1): residual changed; observed:"; head -c 300 "$out"; exit 1
fi
partial_src 'data.q.known = x' "$out"
if ! grep -q '"k=5"' "$out"; then echo "query 'data.q.known = x': expected the known template string to evaluate to \"k=5\" in the residual; observed:"; head -c 300 "$out"; exit 1; fi
got=$("$OPA" eval -d $P/tpl.rego -d $P/data.json -i $P/in1.json -f json 'data.q.a' | jq -c '.result[0].expressions[0].value')
[ "$got" = '"x=3 y=Y"' ] || { echo "full evaluation of data.q.a with input x=3,y=\"Y\": expected \"x=3 y=Y\", observed $got"; exit 1; }
got=$("$OPA" eval -d $P/tpl.rego -d $P/data.json -i $P/in1.json -f json 'data.q.nest' | jq -c '.result[0].expressions[0].value')
[ "$got" = '"o=A i=in=B e=2 tail"' ] || { echo "full evaluation of data.q.nest: expected \"o=A i=in=B e=2 tail\", observed $got"; exit 1; }
exit 0
