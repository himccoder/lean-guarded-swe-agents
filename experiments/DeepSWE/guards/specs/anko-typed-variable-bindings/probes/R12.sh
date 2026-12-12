#!/bin/bash
source /guard/probes/lib.sh
# blank identifier _ is exempt from constraint checking
no_type_error on '_ = 1; _ = "a"; _ = nil'
no_type_error on 'var _: int64 = 1; _ = "a"; _ = nil'
no_type_error on 'var a, _: int64 = 1, 2; _ = "s"; _ = nil'
# the other name in the same declaration is still constrained
expect_err on 'var a, _: int64 = 1, 2; a = "s"' "type error" "a" "string" "int64"
exit 0
