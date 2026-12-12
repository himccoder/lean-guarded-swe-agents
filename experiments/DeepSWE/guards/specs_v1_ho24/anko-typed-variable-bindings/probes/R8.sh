. /guard/probes/lib.sh
run typed 'var x: int64 = 1' 'var x = "s"' 'x = 2.5' 'x'
ok 0; ok 1; ok 2; ok 3 'float64|2.5'
run typed 'var y: int64 = 1' 'var y: string = "a"' 'y = "b"' 'y = 1' 'y' 'var w = 1' 'var w: string = "a"' 'w = 1'
ok 0; ok 1; ok 2; err 3 'type error' y int64 string; ok 4 'string|b'; ok 5; ok 6; err 7 'type error' w int64 string
run typed 'var z: int64 = 1' 'func() { var z = "s"; z = 2.5; return z }()' 'z = "s"' 'func() { var z: string = "a"; z = "b"; return z }()' 'z = 3' 'z'
ok 0; ok 1 'float64|2.5'; err 2 'type error' z string int64; ok 3 'string|b'; ok 4; ok 5 'int64|3'
exit 0
