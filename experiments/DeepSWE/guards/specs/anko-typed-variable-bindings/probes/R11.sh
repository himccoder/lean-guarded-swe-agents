#!/bin/bash
source /guard/probes/lib.sh
# untyped declarations stay dynamic with option on or off; existing var forms unchanged
for m in soft off; do
  expect_ok $m 'var x = 1; x = "a"; x' string a
  expect_ok $m 'var x = 1
func() { x = 2.5 }()
x' float64 2.5
expect_ok $m 'var a, b = 1, "s"; b = 3; a + b' int64 4
expect_ok $m 'var a, b = [1, 2]; a + b' int64 3
expect_ok $m 'var x = 1; x = nil; x' '<nil>' '<nil>'
expect_ok $m 's = 0
for var i = 0; i < 4; i++ { s += i }
s' int64 6
expect_ok $m 'x = 1; x = "a"; x' string a
done
exit 0
