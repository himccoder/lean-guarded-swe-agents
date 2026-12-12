. /guard/probes/lib.sh
run typed 'var f: float64 = 1.5' 'f = 2' 'var i: int64 = 1' 'i = 2.0' 'var s: string = "a"' 's = 5' 'var j: int = goint' 'j = goint' 'var k: int64 = goint' 'j = 5.5' 'f = gostr'
ok 0; err 1 'type error' f int64 float64; ok 2; err 3 'type error' i float64 int64; ok 4; err 5 'type error' s int64 string; ok 6; ok 7; err 8 'type error' k int int64; err 9 'type error' j float64 int; err 10 'type error' f string float64
exit 0
