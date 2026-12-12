#!/bin/bash
source /guard/probes/lib.sh
# unknown type in a typed declaration returns an error containing 'unknown type' or 'undefined type'
for s in 'var x: nosuchtype = 1' 'var x: nosuchtype' 'var a, b: nosuchtype = 1, 2'; do
  run on "$s"; unevaluable "$s"
  case "$R" in
    ERR\|*"unknown type"*|ERR\|*"undefined type"*) ;;
    *) echo "TypedBindings=true, script: $s"; echo "expected an error containing 'unknown type' or 'undefined type'; observed: $R"; exit 1;;
  esac
done
exit 0
