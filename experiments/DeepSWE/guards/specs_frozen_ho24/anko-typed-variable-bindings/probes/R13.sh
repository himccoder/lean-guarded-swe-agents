. /guard/probes/lib.sh
chk() { case "${OUT[$1]}" in ERR\|*unknown\ type*|ERR\|*undefined\ type*) ;; ERR\|*) fail "script \`${SCR[$1]}\`: error must contain 'unknown type' or 'undefined type' but was: ${OUT[$1]#ERR|}";; *) fail "script \`${SCR[$1]}\` should fail (unknown type) but returned ${OUT[$1]#OK|}";; esac; }
run typed 'var x: nosuchtype = 1' 'var y: nosuchtype' 'var a, b: nosuchtype = 1, 2' 'var z: int64 = 1'
chk 0; chk 1; chk 2; ok 3
exit 0
