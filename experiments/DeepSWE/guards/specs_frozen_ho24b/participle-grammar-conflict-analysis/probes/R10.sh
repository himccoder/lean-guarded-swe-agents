#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R10 R10 analyze
zg_report 2
