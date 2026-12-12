#!/bin/bash
# R10: csv output with --by-file (one sorted row per file) of bounded --format-multi is byte-identical to unbounded.
exec bash /guard/probes/identity.sh csv --by-file
