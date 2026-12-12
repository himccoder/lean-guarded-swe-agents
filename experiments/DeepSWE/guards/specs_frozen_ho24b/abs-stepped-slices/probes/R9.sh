#!/bin/bash
# R9: string index and range assignment
source /guard/probes/lib.sh
need_build
S='s = "hello"'
t "$S
s[1] = \"a\"
echo(s)" 'hallo'
t "$S
s[1:3] = \"xy\"
echo(s)" 'hxylo'
t "$S
s[0:5:2] = \"xyz\"
echo(s)" 'xeylz'
t "$S
s[0:5:2] = \"-\"
echo(s)" '-e-l-'
t "$S
s[4:0:-2] = \"ab\"
echo(s)" 'hebla'
t "$S
s[1:4] = \"-\"
echo(s)" 'h---o'
t "$S
s[2:2] = \"\"
echo(s)" 'hello'
t 'u = "日本語テキスト"
u[0:7:2] = "abcd"
echo(u)' 'a本bテcスd'
t 'u = "héllo"
u[1:3] = "é"
echo(u)' 'héélo'
t 'u = "héllo"
u[1] = "e"
echo(u)' 'hello'
te "$S
s[1:3] = \"abc\"" 'range assignment size mismatch: target=2 value=3'
te "$S
s[2:2] = \"x\"" 'range assignment size mismatch: target=0 value=1'
te "$S
s[3:1] = \"ab\"" 'range assignment size mismatch: target=0 value=2'
te "$S
s[0:5:2] = \"ab\"" 'range assignment size mismatch: target=3 value=2'
te "$S
s[1:3] = 5" 'range assignment expects STRING value, got NUMBER'
te "$S
s[0:5:2] = [\"a\", \"b\", \"c\"]" 'range assignment expects STRING value, got ARRAY'
te "$S
s[1] = \"xyz\"" 'index assignment expects single-character STRING value, got 3 characters'
te 'u = "héllo"
u[1] = "éa"' 'index assignment expects single-character STRING value, got 2 characters'
finish
