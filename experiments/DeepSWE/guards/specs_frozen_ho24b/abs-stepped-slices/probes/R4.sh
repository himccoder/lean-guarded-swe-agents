#!/bin/bash
# R4: stepped slices of strings, both directions (ASCII)
source /guard/probes/lib.sh
need_build
S='s = "abcdefghij"'
t "$S
echo(s[1:8:3])" 'beh'
t "$S
echo(s[::2])" 'acegi'
t "$S
echo(s[1::3])" 'beh'
t "$S
echo(s[:6:2])" 'ace'
t "$S
echo(s[4::-1])" 'edcba'
t "$S
echo(s[8:3:-2])" 'ige'
t "$S
echo(s[9:0:-3])" 'jgd'
t "$S
echo(s[5:1:-1])" 'fedc'
t "$S
echo('<' + s[3:3:2] + '>')" '<>'
t "$S
echo('<' + s[2:7:-1] + '>')" '<>'
t "$S
echo(s[7:100:2])" 'hj'
t "$S
echo('<' + s[1:8:3] + '>')" '<beh>'
finish
