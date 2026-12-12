#!/bin/bash
source /guard/probes/lib.sh
run_gc
expect pos.go PNotType "Helper.M" "\"Helper\" is not a type"
expect pos.go PNotTypeQ "other.F.M" "\"F\" is not a type"
expect pos.go PNotTypeVar "Var.M" "\"Var\" is not a type"
finish
