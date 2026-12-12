#!/bin/bash
. /guard/probes/lib.sh
zg_gate tag
zg_go R8 R8 analyze
zg_report 2
