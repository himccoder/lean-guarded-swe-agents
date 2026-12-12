#!/bin/bash
# R3: negative-step slices of arrays
source /guard/probes/lib.sh
need_build
A='a = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t "$A
echo(a[4::-1])" '[4, 3, 2, 1, 0]'
t "$A
echo(a[8:3:-2])" '[8, 6, 4]'
t "$A
echo(a[6:1:-2])" '[6, 4, 2]'
t "$A
echo(a[5:1:-1])" '[5, 4, 3, 2]'
t "$A
echo(a[9:0:-3])" '[9, 6, 3]'
t "$A
echo(a[2:7:-1])" '[]'
t "$A
echo(a[3:3:-1])" '[]'
t "$A
s = -2
echo(a[9:0:s])" '[9, 7, 5, 3, 1]'
finish
