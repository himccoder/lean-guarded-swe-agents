#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R5 R5 analyze
zg_report 2
