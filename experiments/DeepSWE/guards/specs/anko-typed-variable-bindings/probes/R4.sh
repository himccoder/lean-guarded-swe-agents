#!/bin/bash
source /guard/probes/lib.sh
# interface-typed variables accept any value satisfying the interface
expect_ok on 'var x: interface = 1; x = "a"; x = 2.5; x = []int64{1}; x = nil; x = "z"; x' string z
expect_ok on 'var x: interface; x = 1; x' int64 1
# Go interface type 'error' (defined by the runner): accepts values implementing it
expect_ok on 'var e: error = myErr; e = myErr; e' '*errors.errorString' boom
expect_err on 'var e: error = myErr; e = 5' "type error" "e" "int64"
exit 0
