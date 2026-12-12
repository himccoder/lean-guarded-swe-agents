#!/bin/bash
# Default Build (no StrictMode) is unchanged: conflicting grammars still build and parse. Without and with the tag.
. /guard/probes/lib.sh
zg_build_ok plain || { echo "package does not build without tags (see R0)"; exit 2; }
zg_go R12 R12 ""
if [ "$ZG_RC" = 1 ]; then zg_report 2; fi
if [ "$ZG_RC" != 0 ]; then zg_report 2; fi
if zg_build_ok tag; then
  ZG_NOAN=1
  zg_go R12 R12 analyze
  zg_report 2
fi
exit 0
