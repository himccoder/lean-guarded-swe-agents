. /guard/probes/lib.sh
run typed 'var n: int64 = 1' 'n++' 'n' 'n += 5' 'n' 'n = n * 2' 'for i = 0; i < 3; i++ { n += i }' 'n' 'n--' 'n'
ok 0; ok 1; ok 2 'int64|2'; ok 3; ok 4 'int64|7'; ok 5; ok 6; ok 7 'int64|17'; ok 8; ok 9 'int64|16'
run typed 'var a: int64 = 1' 'var b: string = "s"' 'a, b = 2, 3' 'a, b = 5, "t"' 'b += "u"' 'b'
ok 0; ok 1; err 2 'type error' b int64 string; ok 3; ok 4; ok 5 'string|tu'
exit 0
