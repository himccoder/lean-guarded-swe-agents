#!/bin/bash
# R7: existing index and two-part range behavior is unchanged (values measured on the starting repo)
source /guard/probes/lib.sh
need_build
A='a = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]'
t "$A
echo(a[2])" '2'
t "$A
echo(a[-1])" '9'
t "$A
echo(a[2:5])" '[2, 3, 4]'
t "$A
echo(a[:-2])" '[0, 1, 2, 3, 4, 5, 6, 7]'
t "$A
echo(a[3:100])" '[3, 4, 5, 6, 7, 8, 9]'
t "$A
echo(a[7:2])" '[]'
t "$A
echo(a[-20:3])" '[0, 1, 2]'
t "$A
echo(a[8:])" '[8, 9]'
t "$A
echo(a[:3])" '[0, 1, 2]'
t 'echo("abcdef"[1:4])' 'bcd'
t 'echo("abcdef"[-1])' 'f'
t 'echo("abcdef"[2])' 'c'
t 'echo("abcdef"[:-1])' 'abcde'
t 'echo("abcdef"[2:-10] + "|")' '|'
t 'echo("abcdef"[2:1] + "|")' '|'
t 'echo("abcdef"[10] + "|")' '|'
t 'echo("abcdef"[3:])' 'def'
te 'echo([1, 2, 3][0:{}])' 'index ranges can only be numerical: got "{}" (type HASH)'
te 'echo("abc"[0:{}])' 'index ranges can only be numerical: got "{}" (type HASH)'
te 'echo([1, 2, 3]["x":2])' 'index operator not supported: x on ARRAY'
te 'echo("abc"["x":2])' 'index operator not supported: x on STRING'
t 'h = {"a": [1, 2, 3], "b": 2}
echo(h["a"][1:])
echo(h["b"])' '[2, 3]
2'
# single-index assignment keeps working
t 'a = [1, 2]
a[0] = 99
a[1] += 10
a[4] = 9
echo(a)' '[99, 12, null, null, 9]'
te 'a = [1, 2]
a[-1] = 9' 'index out of range: -1'
t 'h = {"a": 1}
h["a"] = 5
h["b"] = 6
echo(h["a"] + h["b"])' '11'
finish
