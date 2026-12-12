. /guard/probes/lib.sh
run typed 'var i: int64; i' 'var s: string; s' 'var b: bool; b' 'var f: float64; f' 'var n: int; n' 'var sl: []int64; len(sl)' 'var m: map[string]int64; len(m)' 'var p, q: string; p + q + "z"'
ok 0 'int64|0'; ok 1 'string|'; ok 2 'bool|false'; ok 3 'float64|0'; ok 4 'int|0'; ok 5 'int64|0'; ok 6 'int64|0'; ok 7 'string|z'
# the zero-initialised binding is still constrained
run typed 'var i: int64' 'i = "s"' 'i' 'var f: float64' 'f = 3' 'var t: string' 't = 1.5'
ok 0; err 1 'type error' i string int64; ok 2 'int64|0'; ok 3; err 4 'type error' f int64 float64; ok 5; err 6 'type error' t float64 string
exit 0
