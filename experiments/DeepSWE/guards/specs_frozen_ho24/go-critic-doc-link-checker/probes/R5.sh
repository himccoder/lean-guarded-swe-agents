#!/bin/bash
source /guard/probes/lib.sh
run_gc
expect pos.go PLocalMember "Local.Nope" "type \"Local\" has no method or field \"Nope\""
expect pos.go PLocalType "Nope.M" "type \"Nope\" not found in current package"
expect pos.go PPkgMember "other.T.Nope" "type \"T\" has no method or field \"Nope\""
expect pos.go PPkgType "other.Nope.M" "type \"Nope\" not found in package \"other\""
expect pos.go PIface "other.I.Nope" "type \"I\" has no method or field \"Nope\""
finish
