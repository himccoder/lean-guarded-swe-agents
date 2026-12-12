#!/bin/bash
# R12: stepped slices coexist with other syntax, nested indexing, expressions and functions
source /guard/probes/lib.sh
need_build
A='a = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t "$A
echo(a[::2][1:])" '[2, 4, 6, 8]'
t "$A
echo(a[1:8:3][0:3:2])" '[1, 7]'
t 'm = [[1, 2, 3, 4, 5], [6, 7, 8, 9, 10]]
echo(m[1][::2])
echo(m[0][1::2])' '[6, 8, 10]
[2, 4]'
t "$A
echo(a[len(a) - 1::-4])" '[9, 5, 1]'
t "$A
g = f(x) { x[::3] }
echo(g(a))" '[0, 3, 6, 9]'
t 'h = {"a": [1, 2, 3, 4, 5], "b": "hello"}
echo(h["a"][::2])
echo(h["b"][1::2])' '[1, 3, 5]
el'
t 'h = {"a": 1, "b": [1, 2, 3]}
echo(h["a"])
echo(h["b"][1])
echo(h["b"][1:])' '1
2
[2, 3]'
t 's = "abcdef"
x = s[::2] + s[1::2]
echo(x)' 'acebdf'
finish
