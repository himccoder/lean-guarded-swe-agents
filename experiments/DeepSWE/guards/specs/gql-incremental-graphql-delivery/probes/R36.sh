#!/bin/bash
# R36: work happens on a new branch created from the base (default branch here is master; text says main)
cd /app || exit 2
G="git -c safe.directory=/app"
BASE=f07c89f8f065010a36b4263eded209b2b1d37063
br=$($G rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "git rev-parse failed"; exit 2; }
if [ "$br" = "HEAD" ]; then echo "HEAD is detached; expected work committed on a new named branch"; exit 1; fi
if [ "$br" = "master" ] || [ "$br" = "main" ]; then echo "current branch is '$br'; expected a new branch created from main (here: master at $BASE)"; exit 1; fi
if ! $G merge-base --is-ancestor $BASE HEAD 2>/dev/null; then echo "branch '$br' does not descend from the base commit $BASE of main"; exit 1; fi
echo "on branch $br (descends from base)"; exit 0
