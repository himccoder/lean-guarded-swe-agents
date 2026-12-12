#!/bin/bash
# R10: string indexing and slicing work on runes (single index, two-part and three-part ranges)
source /guard/probes/lib.sh
need_build
U='u = "héllo wörld"'
W='w = "日本語テキスト"'
t "$U
echo(u[1])" 'é'
t "$U
echo(u[-1])" 'd'
t "$U
echo(u[7])" 'ö'
t "$U
echo(u[1:4])" 'éll'
t "$U
echo(u[7:])" 'örld'
t "$U
echo(u[:5])" 'héllo'
t "$U
echo(u[0:11:2])" 'hlowrd'
t "$U
echo(u[7::2])" 'öl'
t "$U
echo(u[10:5:-1])" 'dlröw'
t "$U
echo(u[4::-2])" 'olh'
t "$W
echo(w[2])" '語'
t "$W
echo(w[-1])" 'ト'
t "$W
echo(w[1:3])" '本語'
t "$W
echo(w[::2])" '日語キト'
t "$W
echo(w[5:1:-2])" 'ステ'
t "$W
echo(w[4::-1])" 'キテ語本日'
finish
