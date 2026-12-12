#!/bin/bash
# R11 (ambiguous): omitted bounds with a negative step follow the Python convention
source /guard/probes/lib.sh
need_build
A='a = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t "$A
echo(a[::-1])" '[9, 8, 7, 6, 5, 4, 3, 2, 1, 0]'
t "$A
echo(a[::-3])" '[9, 6, 3, 0]'
t "$A
echo(a[:3:-1])" '[9, 8, 7, 6, 5, 4]'
t 'echo("abcde"[::-1])' 'edcba'
t 'echo("abcdef"[:2:-2])' 'fd'
finish
