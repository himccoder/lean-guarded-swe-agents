#!/bin/bash
# R2: positive-step slices of arrays
source /guard/probes/lib.sh
need_build
A='a = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t "$A
echo(a[1:8:3])" '[1, 4, 7]'
t "$A
echo(a[0:10:5])" '[0, 5]'
t "$A
echo(a[::2])" '[0, 2, 4, 6, 8]'
t "$A
echo(a[1::3])" '[1, 4, 7]'
t "$A
echo(a[:6:2])" '[0, 2, 4]'
t "$A
echo(a[2:7:1])" '[2, 3, 4, 5, 6]'
t "$A
echo(a[::1])" '[0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t "$A
echo(a[3:3:2])" '[]'
t "$A
echo(a[6:2:2])" '[]'
t "$A
echo(a[7:100:2])" '[7, 9]'
t "$A
i = 1
echo(a[i:i + 7:i + 2])" '[1, 4, 7]'
finish
