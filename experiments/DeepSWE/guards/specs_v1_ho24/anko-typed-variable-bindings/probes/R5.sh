. /guard/probes/lib.sh
run typed 'var x: int64 = 1' 'func() { x = "s" }()' 'if true { x = "s" }' 'for i = 0; i < 1; i++ { x = "s" }' 'func() { func() { x = nil }() }()' 'func() { x = 7 }()' 'x' 'if true { x = 8 }' 'x' 'f = func() { var y: int64 = 1; g = func() { y = "s" }; g() }; f()' 'for i = 0; i < 1; i++ { var z: string = "a"; z = 1 }'
ok 0; err 1 'type error' x string int64; err 2 'type error' x string int64; err 3 'type error' x string int64; err 4 'type error' x int64 '<nil>' ; ok 5; ok 6 'int64|7'; ok 7; ok 8 'int64|8'; err 9 'type error' y string int64; err 10 'type error' z int64 string
exit 0
