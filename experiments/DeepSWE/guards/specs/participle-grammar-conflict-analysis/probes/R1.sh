#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R1 R1 analyze
zg_report 2
