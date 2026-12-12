. /guard/probes/lib.sh
# numeric literals are int64 / float64, so with no implicit conversion they only fit int64 / float64 constraints
run typed 'var a: int64 = 1' 'var b: float64 = 1.5' 'var c: float64 = 1' 'var d: int64 = 1.5' 'var e: int32 = 1' 'var f: float32 = 1.5'
ok 0; ok 1; err 2 'type error' c int64 float64; err 3 'type error' d float64 int64; err 4 'type error' e int64 int32; err 5 'type error' f float64 float32
exit 0
