. /guard/probes/lib.sh
run typed 'var _: int64 = 1' '_ = "s"' '_ = nil' '_ = 2.5' 'var a, _: int64 = 1, 2' 'a = 3' 'a = "s"' '_ = "again"' 'var n: int64 = 1' 'n = "s"'
ok 0; ok 1; ok 2; ok 3; ok 4; ok 5; err 6 'type error' a string int64; ok 7; ok 8; err 9 'type error' n string int64
exit 0
