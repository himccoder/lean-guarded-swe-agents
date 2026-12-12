#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R3 R3 analyze
zg_report 2
