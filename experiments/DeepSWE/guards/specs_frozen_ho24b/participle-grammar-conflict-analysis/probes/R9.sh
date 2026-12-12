#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R9 R9 analyze
zg_report 2
