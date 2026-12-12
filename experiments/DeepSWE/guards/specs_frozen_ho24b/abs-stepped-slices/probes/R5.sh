#!/bin/bash
# R5: step 0 raises "slice step cannot be 0"
source /guard/probes/lib.sh
need_build
M='slice step cannot be 0'
A='a = [0, 1, 2, 3, 4, 5]'
te "$A
echo(a[0:5:0])" "$M"
te "$A
echo(a[::0])" "$M"
te "$A
echo(a[2::0])" "$M"
te "$A
echo(a[5:2:0])" "$M"
te "$A
z = 0
echo(a[1:3:z])" "$M"
te 'echo("abcdef"[0:5:0])' "$M"
te 'echo("abcdef"[::0])' "$M"
te 'echo("abcdef"[:3:0])' "$M"
finish
