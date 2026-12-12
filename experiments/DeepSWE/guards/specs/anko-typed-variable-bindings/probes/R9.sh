#!/bin/bash
source /guard/probes/lib.sh
# typed declarations without initial value get the Go zero value (option on and off)
for m in on off; do
  expect_ok $m 'var x: int64; x' int64 0
  expect_ok $m 'var x: int; x' int 0
  expect_ok $m 'var s: string; s' string ""
  expect_ok $m 'var b: bool; b' bool false
  expect_ok $m 'var f: float64; f' float64 0
  expect_ok $m 'var r: rune; r' int32 0
  expect_ok $m 'var a, b: string; a + b' string ""
  run $m 'var s: []int64; len(s)'; unevaluable s
  [ "$R" = "OK|int64|0" ] || { echo "TypedBindings=$m, script: var s: []int64; len(s)"; echo "expected 0 (zero value of a slice has length 0); observed: $R"; exit 1; }
  run $m 'var s: map[string]int64; len(s)'; unevaluable m
  [ "$R" = "OK|int64|0" ] || { echo "TypedBindings=$m, script: var s: map[string]int64; len(s)"; echo "expected 0; observed: $R"; exit 1; }
done
expect_ok on 'var p: *int64; p == nil' bool true
expect_ok on 'var i: interface; i == nil' bool true
exit 0
