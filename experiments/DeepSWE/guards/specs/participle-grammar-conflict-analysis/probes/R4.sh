#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R4 R4 analyze
zg_report 2
