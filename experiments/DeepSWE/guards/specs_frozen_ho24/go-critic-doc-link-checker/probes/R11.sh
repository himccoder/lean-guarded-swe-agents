#!/bin/bash
source /guard/probes/lib.sh
run_gc
expect pos.go PNoImport "fmt.Println" "package \"fmt\" is not imported"
finish
