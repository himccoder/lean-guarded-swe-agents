#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R6 R6 analyze
zg_report 2
