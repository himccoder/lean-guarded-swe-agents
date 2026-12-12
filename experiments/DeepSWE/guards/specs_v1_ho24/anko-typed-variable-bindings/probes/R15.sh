. /guard/probes/lib.sh
# TypedBindings disabled (default): syntax parses and runs; assignments are dynamic
run plain 'var x: int64 = 10' 'x' 'x = "s"' 'x' 'x = nil' 'var a, b: int64 = 1, 2' 'a + b' 'var y: int64' 'y = "s"' 'y' 'var m: map[string]int64' 'var q: string = "a"; q = 5; q'
ok 0; ok 1 'int64|10'; ok 2; ok 3 'string|s'; ok 4; ok 5; ok 6 'int64|3'; ok 7; ok 8; ok 9 'string|s'; ok 10; ok 11 'int64|5'
exit 0
