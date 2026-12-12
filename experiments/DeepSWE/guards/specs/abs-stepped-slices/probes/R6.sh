#!/bin/bash
# R6: error formats for non-numeric components of stepped slices
source /guard/probes/lib.sh
need_build
A='a = [0, 1, 2, 3, 4, 5]'
te "$A
echo(a[\"x\":2:1])" 'index operator not supported: x on ARRAY'
te "$A
echo(a[\"x\"::2])" 'index operator not supported: x on ARRAY'
te "$A
echo(a[true:4:2])" 'index operator not supported: true on ARRAY'
te 'echo("abcdef"["x":2:1])' 'index operator not supported: x on STRING'
te 'echo("abcdef"["x"::2])' 'index operator not supported: x on STRING'
te "$A
echo(a[0:\"x\":1])" 'index ranges can only be numerical: got "x" (type STRING)'
te "$A
echo(a[0:2:\"x\"])" 'index ranges can only be numerical: got "x" (type STRING)'
te "$A
echo(a[1::\"x\"])" 'index ranges can only be numerical: got "x" (type STRING)'
te "$A
echo(a[::{}])" 'index ranges can only be numerical: got "{}" (type HASH)'
te 'echo("abcdef"[0:"x":1])' 'index ranges can only be numerical: got "x" (type STRING)'
te 'echo("abcdef"[0:2:"x"])' 'index ranges can only be numerical: got "x" (type STRING)'
te 'echo("abcdef"[::{}])' 'index ranges can only be numerical: got "{}" (type HASH)'
finish
