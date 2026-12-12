. /guard/probes/lib.sh
run typed 'var x: int64 = 10; x' 'var y: int64; y' 'var a, b: int64 = 1, 2; a + b * 10' 'var s: string = "hi"; s'
ok 0 'int64|10'; ok 1; ok 2 'int64|21'; ok 3 'string|hi'
run typed 'var a, b: int64 = 1, 2' 'a = "x"' 'b = "x"' 'a = 5' 'b = 6' 'a * 10 + b'
ok 0; err 1 'type error' a string int64; err 2 'type error' b string int64; ok 3; ok 4; ok 5 'int64|56'
exit 0
