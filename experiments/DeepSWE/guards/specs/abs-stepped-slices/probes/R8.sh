#!/bin/bash
# R8: array range assignment (two-part and three-part), broadcast, size mismatch
source /guard/probes/lib.sh
need_build
A='a = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t "$A
a[1:3] = [10, 20]
echo(a)" '[0, 10, 20, 3, 4, 5, 6, 7, 8, 9]'
t "$A
a[0:10:3] = [1, 2, 3, 4]
echo(a)" '[1, 1, 2, 2, 4, 5, 3, 7, 8, 4]'
t "$A
a[::3] = [11, 22, 33, 44]
echo(a)" '[11, 1, 2, 22, 4, 5, 33, 7, 8, 44]'
t "$A
a[4:0:-2] = [100, 200]
echo(a)" '[0, 1, 200, 3, 100, 5, 6, 7, 8, 9]'
t "$A
a[2:5] = 0
echo(a)" '[0, 1, 0, 0, 0, 5, 6, 7, 8, 9]'
t "$A
a[1:9:4] = 77
echo(a)" '[0, 77, 2, 3, 4, 77, 6, 7, 8, 9]'
t "$A
a[2:4] = \"z\"
echo(a)" '[0, 1, "z", "z", 4, 5, 6, 7, 8, 9]'
t "$A
a[3:3] = []
echo(a)" '[0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t 'm = [[0, 1, 2, 3], [4, 5]]
m[0][1:3] = [9, 9]
echo(m)' '[[0, 9, 9, 3], [4, 5]]'
te "$A
a[1:3] = [1, 2, 3]" 'range assignment size mismatch: target=2 value=3'
te "$A
a[0:10:2] = [1]" 'range assignment size mismatch: target=5 value=1'
te "$A
a[3:3] = [1]" 'range assignment size mismatch: target=0 value=1'
te "$A
a[5:2] = [1, 2]" 'range assignment size mismatch: target=0 value=2'
te "$A
a[::-3] = [1, 2, 3]" 'range assignment size mismatch: target=4 value=3'
finish
