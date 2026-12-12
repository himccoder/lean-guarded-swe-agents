#!/bin/bash
source /guard/probes/lib.sh
# nil assignment valid for interface, slice, map, pointer, channel types
for t in interface '[]int64' 'map[string]int64' '*int64' 'chan int64'; do
  expect_ok_any on "var v: $t; v = nil"
done
expect_ok_any on 'var v: interface = 1; v = nil'
expect_ok_any on 'var v: []int64 = []int64{1}; v = nil'
expect_ok_any on 'var v: *int64 = new(int64); v = nil'
exit 0
