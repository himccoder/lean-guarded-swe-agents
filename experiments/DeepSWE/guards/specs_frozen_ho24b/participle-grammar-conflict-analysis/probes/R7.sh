#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R7 R7 analyze
zg_report 2
