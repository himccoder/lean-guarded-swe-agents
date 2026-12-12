#!/bin/bash
source /guard/probes/lib.sh
# Go API (m=reuse): residual queries / support modules must not contain internal.template_string
[ -x "$PGO" ] || { echo "probe setup: partialgo driver not built"; exit 2; }
for q in 'data.q.nest' 'data.q.neg' 'data.q.a'; do
  out="$T/R9.out"
  "$PGO" reuse $P/tpl.rego "$q" input > "$out" 2>&1; rc=$?
  if [ $rc -ne 0 ]; then echo "rego driver failed ($q): $(head -c 300 "$out")"; exit 2; fi
  if grep -q '^AST_LEAK=true' "$out" || grep -q 'internal\.template_string' "$out"; then
    echo "rego.PartialResult().Rego(...).Partial() for query '$q' with unknowns [input] still returns internal.template_string:"
    grep -m3 'internal\.template_string' "$out" | cut -c1-300; exit 1
  fi
  if ! grep -q '^AST_TEMPLATE=true' "$out"; then
    echo "rego partial ($q): no *ast.TemplateString term in the returned queries/support modules; output:"; tail -n +3 "$out" | head -c 300; exit 1
  fi
done
exit 0
