. /guard/probes/lib.sh
# type-mismatch message: 'type error', variable name, source type, declared target type (reflected Go names)
run typed 'var count: int64 = 1' 'count = "s"' 'var r: rune = gorune' 'r = "s"' 'r = 5' 'var by: byte = gobyte' 'by = "s"' 'by = 5' 'var rate: float64 = 1.5' 'rate = true' 'var flag: bool = true' 'flag = 1'
ok 0; err 1 'type error' count string int64
ok 2; err 3 'type error' r string int32; err 4 'type error' r int64 int32
ok 5; err 6 'type error' by string uint8; err 7 'type error' by int64 uint8
ok 8; err 9 'type error' rate bool float64; ok 10; err 11 'type error' flag int64 bool
exit 0
