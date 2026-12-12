. /guard/probes/lib.sh
run typed 'var a: interface = 1' 'a = "s"' 'a = 2.5' 'a = nil' 'var s: Stringer = dur' 's = dur' 's = 5' 's = "str"' 'var t: Stringer = 5' 's = nil'
ok 0; ok 1; ok 2; ok 3; ok 4; ok 5; err 6 'type error' s int64 Stringer; err 7 'type error' s string Stringer; err 8 'type error' t int64 Stringer; ok 9
exit 0
